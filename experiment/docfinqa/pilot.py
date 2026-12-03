"""One-day feasibility pilot on DocFinQA: does an agent beat a single prompt when the document is too long?

Only the DEV split is used (780 questions, 197 filings). The test split is not downloaded.

  python -m experiment.docfinqa.pilot download
  python -m experiment.docfinqa.pilot subset [--n 100]     one question per filing, stratified by filing length
  python -m experiment.docfinqa.pilot run <arm> [--workers 4] [--limit N]
  python -m experiment.docfinqa.pilot report

Arms (same model, same system prompt "You are a financial analyst.", one run each):
  closed  question only, no document                          -> how much the model already "knows"
  full    whole filing in one prompt, cut at FULL_CAP chars    -> the single-prompt baseline
  rag     10 passages picked by keyword search (BM25), no tools-> retrieval only
  agent   filing as a file; the model may search it (Grep/Read) and run python3 for arithmetic -> minimal agent
"""
import argparse
import collections
import concurrent.futures as cf
import hashlib
import json
import math
import os
import random
import re
import subprocess
import tempfile
import urllib.request

import numpy as np
import pandas as pd

from ..edinet import llm
from . import score

DATA = "data/docfinqa/dev.json"
URL = "https://huggingface.co/datasets/kensho/DocFinQA/resolve/main/dev.json"
OUT = "results/docfinqa/pilot"
SEED = 20261203
MODEL = "claude-sonnet-5-5"
FULL_CAP = 2_000_000      # no filing in dev is longer; the longest (1.58M characters, about 550k tokens) fits in one prompt
CHUNK, OVERLAP, TOPK = 2750, 550, 10   # the paper's chunking: 2,750 characters with 20% overlap
ARMS = ["closed", "full", "rag", "agent"]

FORMAT = ('Respond with a JSON object in a ```json block with two keys: "reasoning" (brief: the figures you used and '
          'the calculation) and "answer" (the final number only; add a % sign if it is a percentage; no currency '
          'symbols, units or words).')
P_CLOSED = ("Answer the question below. It is about one company's annual report (SEC Form 10-K), but the report is "
            "NOT provided. Answer from what you know; if you cannot know, give your best numeric guess.\n\n"
            "Question: {q}\n\n" + FORMAT)
P_FULL = ("Below is a company's annual report (SEC Form 10-K){cut}. Answer the question that follows it.\n\n"
          "<report>\n{doc}\n</report>\n\nQuestion: {q}\n\n" + FORMAT)
P_RAG = ("Below are {k} passages from a company's annual report (SEC Form 10-K). A keyword search judged them the most "
         "relevant to the question; the rest of the report is not shown. Answer the question that follows.\n\n"
         "{passages}\n\nQuestion: {q}\n\n" + FORMAT)
P_AGENT = ("A company's annual report (SEC Form 10-K) is in the file report.txt in the current directory "
           "({n:,} characters - too long to read in one go). Answer the question below.\n"
           "Use Grep and Read to find the relevant passages and tables in report.txt, and run python3 (Bash tool) for "
           "any arithmetic. Do not use any other source.\n\nQuestion: {q}\n\nWhen you are done, " + FORMAT[0].lower()
           + FORMAT[1:])
AGENT_FLAGS = ["--tools", "Read,Grep,Bash", "--allowedTools", "Read", "Grep", "Bash(python3:*)",
               "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]


def load():
    d = json.load(open(DATA, encoding="utf-8"))
    for i, r in enumerate(d):
        r["idx"] = i
        r["Context"] = r["Context"].replace("\t", " ")
    return d


def make_subset(n):
    d = load()
    by_doc = collections.defaultdict(list)
    for r in d:
        by_doc[hashlib.md5(r["Context"].encode()).hexdigest()[:12]].append(r)
    rng = random.Random(SEED)
    docs = sorted(by_doc, key=lambda h: len(by_doc[h][0]["Context"]))
    thirds = [docs[i * len(docs) // 3:(i + 1) * len(docs) // 3] for i in range(3)]
    rows = []
    for t, group in enumerate(thirds):
        for h in rng.sample(group, min(len(group), n // 3 + (1 if t < n % 3 else 0))):
            r = rng.choice(by_doc[h])
            rows.append({"idx": r["idx"], "doc": h, "chars": len(r["Context"]), "length_third": t + 1,
                         "question": r["Question"], "gold": r["Answer"]})
    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(rows).to_csv(f"{OUT}/subset.csv", index=False)
    return rows


def chunks(doc):
    step = CHUNK - OVERLAP
    return [doc[i:i + CHUNK] for i in range(0, max(1, len(doc) - OVERLAP), step)]


def bm25_top(parts, query, k=TOPK, k1=1.5, b=0.75):
    tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    tfs = [collections.Counter(tok(p)) for p in parts]
    lens = np.array([sum(t.values()) for t in tfs]) + 1e-9
    avg, n = lens.mean(), len(parts)
    scores = np.zeros(n)
    for term in set(tok(query)):
        f = np.array([t.get(term, 0) for t in tfs], dtype=float)
        df = (f > 0).sum()
        if df == 0:
            continue
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        scores += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * lens / avg))
    top = np.argsort(-scores)[:k]
    return sorted(int(i) for i in top)  # in document order


def build(arm, row, doc):
    q = row["question"]
    if arm == "closed":
        return P_CLOSED.format(q=q), None
    if arm == "full":
        cut = "" if len(doc) <= FULL_CAP else f" (only the first {FULL_CAP:,} of its {len(doc):,} characters fit)"
        return P_FULL.format(doc=doc[:FULL_CAP], q=q, cut=cut), None
    if arm == "rag":
        parts = chunks(doc)
        top = bm25_top(parts, q)
        passages = "\n\n".join(f"<passage {j + 1}>\n{parts[i]}\n</passage {j + 1}>" for j, i in enumerate(top))
        return P_RAG.format(k=len(top), passages=passages, q=q), None
    if arm == "agent":
        return P_AGENT.format(n=len(doc), q=q), {"report.txt": doc}
    raise ValueError(arm)


def call(prompt, raw_path, flags, files=None, timeout=1500):
    cmd = ["claude", "-p", "--model", MODEL, "--system-prompt", llm.SYSTEM, *flags, *llm.STREAM]
    with tempfile.TemporaryDirectory(prefix="docfinqa_jail_") as jail:
        for name, text in (files or {}).items():
            with open(os.path.join(jail, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        p = subprocess.run(cmd, cwd=jail, input=prompt, capture_output=True, text=True, timeout=timeout)
    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
    lines = [l for l in p.stdout.splitlines() if l.strip().startswith("{") and '"type":"stream_event"' not in l[:60]]
    with open(raw_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return llm.load_events(raw_path), p.stderr[-300:]


def tool_calls(events):
    out = []
    for e in events:
        for c in ((e.get("message") or {}).get("content") or []) if e.get("type") == "assistant" else []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                i = c.get("input") or {}
                out.append([c.get("name"), str(i.get("command") or i.get("pattern") or i.get("file_path") or i)[:300]])
    return out


def run(arm, workers, limit=None):
    sub = pd.read_csv(f"{OUT}/subset.csv").to_dict("records")[:limit]
    docs = {r["idx"]: r["Context"] for r in load()}
    out_dir = f"{OUT}/{arm}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["idx"]] = r
    flags = AGENT_FLAGS if arm == "agent" else llm.OFFLINE

    def one(row):
        prompt, files = build(arm, row, docs[row["idx"]])
        rec = {"idx": row["idx"], "arm": arm, "gold": row["gold"], "prompt_chars": len(prompt)}
        for attempt in (1, 2):
            try:
                ev, err = call(prompt, f"{out_dir}/raw/{row['idx']}.jsonl", flags, files)
                v = llm.verify(ev)
            except Exception as ex:
                rec.update(error=repr(ex)[:200], attempt=attempt)
                continue
            js = llm.extract_json(v["answer"]) or {}
            tc = tool_calls(ev)
            rec.update(answer=js.get("answer"), reasoning=js.get("reasoning"), completed=v["completed"],
                       offline_all_pass=v["all_pass"], num_turns=v["num_turns"], cost_usd=v["cost_usd"],
                       input_tokens=v["input_tokens"], output_tokens=v["output_tokens"], duration_ms=v["duration_ms"],
                       served_models=v["served_models"], n_tool_calls=len(tc), tool_calls=tc, attempt=attempt,
                       raw_answer=None if js else (v["answer"][:1500] or err))
            rec.pop("error", None)
            if v["completed"] and js.get("answer") is not None:
                break
        return rec

    todo = [r for r in sub if (done.get(r["idx"]) or {}).get("answer") is None]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["idx"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    with open(path, "w", encoding="utf-8") as fh:
        for r in sub:
            if r["idx"] in done:
                fh.write(json.dumps(done[r["idx"]], ensure_ascii=False) + "\n")


def mcnemar_exact(a, b):
    """Two-sided exact test on the questions where exactly one of the two arms is right."""
    n01, n10 = int(((a == 0) & (b == 1)).sum()), int(((a == 1) & (b == 0)).sum())
    n, k = n01 + n10, min(n01, n10)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    return n01, n10, p


def report():
    sub = pd.read_csv(f"{OUT}/subset.csv").set_index("idx")
    ok, rows = {}, []
    for arm in ARMS:
        p = f"{OUT}/{arm}/preds.jsonl"
        if not os.path.exists(p):
            continue
        d = pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")]).set_index("idx").reindex(sub.index)
        d = d[d.arm.notna()]
        if not len(d):
            continue
        s = np.array([score.match(a, g) for a, g in zip(d.answer, sub.gold[d.index])], dtype=int)
        le = np.array([score.match(a, g, lenient=True) for a, g in zip(d.answer, sub.gold[d.index])], dtype=int)
        ok[arm] = pd.Series(s, index=d.index)
        third = sub.length_third[d.index].values
        rows.append({"arm": arm, "n": len(d), "answered": int(d.answer.notna().sum()), "acc": s.mean(),
                     "acc_lenient_sign": le.mean(),
                     **{f"acc_third{t}": s[third == t].mean() for t in (1, 2, 3)},
                     "cost_per_q": d.cost_usd.mean(), "input_tokens": d.input_tokens.mean(),
                     "turns": d.num_turns.mean(), "tool_calls": d.n_tool_calls.mean(),
                     "seconds": d.duration_ms.mean() / 1000, "total_cost": d.cost_usd.sum()})
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    t = pd.DataFrame(rows)
    t.to_csv(f"{OUT}/tables/arms.csv", index=False)
    pairs = []
    for a, b in [("full", "agent"), ("full", "rag"), ("rag", "agent"), ("closed", "full")]:
        if a in ok and b in ok:
            j = ok[a].index.intersection(ok[b].index)
            n01, n10, p = mcnemar_exact(ok[a][j].values, ok[b][j].values)
            pairs.append({"comparison": f"{b} vs {a}", "n": len(j), "acc_a": ok[a][j].mean(), "acc_b": ok[b][j].mean(),
                          "diff": ok[b][j].mean() - ok[a][j].mean(), "only_b_right": n01, "only_a_right": n10,
                          "mcnemar_p": p})
    pd.DataFrame(pairs).to_csv(f"{OUT}/tables/paired.csv", index=False)
    pd.DataFrame(ok).join(sub[["gold", "chars", "length_third"]]).to_csv(f"{OUT}/tables/correct.csv")
    pd.set_option("display.width", 250)
    print(t.round(3).to_string(index=False), "\n")
    print(pd.DataFrame(pairs).round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["download", "subset", "run", "report"])
    ap.add_argument("arm", nargs="?")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if a.cmd == "download":
        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        urllib.request.urlretrieve(URL, DATA)
    elif a.cmd == "subset":
        r = make_subset(a.n)
        print(len(r), "questions;", pd.DataFrame(r).groupby("length_third").chars.agg(["size", "min", "max"]))
    elif a.cmd == "run":
        run(a.arm, a.workers, a.limit)
    else:
        report()
