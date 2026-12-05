"""Feasibility pilot on FinLongDocQA: does an agent beat a single prompt when the evidence is spread over pages?

Data (not committed): data/finlongdocqa/dataset_qa.jsonl from Hugging Face `Amian/FinLongDocQA` and
data/finlongdocqa/reports/<ticker>/<year>.md from the Google Drive link in the dataset README. The benchmark has
one split only, so the pilot questions (results/finlongdocqa/pilot/subset.csv) must be left out of any later
final evaluation.

  python -m experiment.finlongdocqa.pilot subset [--n 100]
  python -m experiment.finlongdocqa.pilot run <arm> [--workers 4] [--limit N]
  python -m experiment.finlongdocqa.pilot report

Arms: the same four as the DocFinQA pilot (closed, full, rag, agent), same model and system prompt, one run each.
The only change to the reports is cosmetic: runs of spaces and of table-rule dashes are collapsed (no content
is removed); every arm gets the same text.

Scoring
  tol     the paper's Tolerance Accuracy: |pred - gold| <= 1e-4 + 1e-3 * |gold|, after rounding the prediction to
          two decimals (the gold answers are rounded to two decimals)  -> primary
  lenient our DocFinQA rule (within the gold answer's rounding or 1%, percent/fraction forgiven)
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import random
import re

import numpy as np
import pandas as pd

from ..docfinqa import pilot as dq
from ..docfinqa import score
from ..edinet import llm

ROOT = "data/finlongdocqa"
OUT = "results/finlongdocqa/pilot"
SEED = 20261205
TOPK = 10  # pages given to the `rag` arm
ARMS = ["closed", "full", "rag", "agent"]

FORMAT = ('Respond with a JSON object in a ```json block with two keys: "reasoning" (brief: the figures you used, the '
          'pages they are on, and the calculation) and "answer" (the final number only, rounded to two decimal '
          'places; a percentage is given in percent without the % sign, e.g. 12.81; no currency symbols, units or '
          'words).')
HEAD = "Company ticker: {company}. Fiscal year: {year}.\n"
P_CLOSED = (HEAD + "Answer the question below about this company's annual report (SEC Form 10-K). The report is NOT "
            "provided. Answer from what you know; if you cannot know, give your best numeric guess.\n\n"
            "Question: {q}\n\n" + FORMAT)
P_FULL = (HEAD + "Below is the company's annual report (SEC Form 10-K) for that year, page by page. Answer the question "
          "that follows it.\n\n<report>\n{doc}\n</report>\n\nQuestion: {q}\n\n" + FORMAT)
P_RAG = (HEAD + "Below are {k} pages from the company's annual report (SEC Form 10-K) for that year. A keyword search "
         "judged them the most relevant to the question; the rest of the report is not shown. Answer the question "
         "that follows.\n\n{passages}\n\nQuestion: {q}\n\n" + FORMAT)
P_AGENT = (HEAD + "The company's annual report (SEC Form 10-K) for that year is in the file report.md in the current "
           "directory ({n:,} characters, {pages} pages marked by '# Page N' headings - too long to read in one go). "
           "Answer the question below.\nUse Grep and Read to find the relevant passages and tables in report.md, and "
           "run python3 (Bash tool) for any arithmetic. Do not use any other source.\n\nQuestion: {q}\n\n"
           "When you are done, " + FORMAT[0].lower() + FORMAT[1:])


def normalise(text):
    text = re.sub(r"[ \t]{2,}", " ", text)
    return re.sub(r"-{4,}", "---", text)


def report_text(company, year):
    with open(f"{ROOT}/reports/{company}/{year}.md", encoding="utf-8") as fh:
        return normalise(fh.read())


def pages(doc):
    """-> list of (page number, text including its heading)."""
    parts = re.split(r"(?m)^# Page (\d+)\s*$", doc)
    return [(int(parts[i]), f"# Page {parts[i]}\n{parts[i + 1].strip()}") for i in range(1, len(parts) - 1, 2)]


def load_qa():
    return [json.loads(l) for l in open(f"{ROOT}/dataset_qa.jsonl", encoding="utf-8")]


def stratum(span):
    return "near (<=3 pages apart)" if span <= 3 else ("far (>40 pages apart)" if span > 40 else "middle (4-40)")


def make_subset(n):
    rng = random.Random(SEED)
    qa = load_qa()
    for q in qa:
        q["span"] = max(q["page_numbers"]) - min(q["page_numbers"])
        q["stratum"] = stratum(q["span"])
    order = ["near (<=3 pages apart)", "middle (4-40)", "far (>40 pages apart)"]
    used, rows = set(), []
    for k, s in enumerate(order):
        pool = [q for q in qa if q["stratum"] == s]
        rng.shuffle(pool)
        want = n // 3 + (1 if k < n % 3 else 0)
        for q in pool:
            if want == 0:
                break
            if q["company"] in used:      # one question per company
                continue
            used.add(q["company"])
            doc = report_text(q["company"], q["year"])
            rows.append({"id": q["id"], "company": q["company"], "year": q["year"], "type": q["type"],
                         "stratum": s, "span": q["span"], "evidence_pages": json.dumps(q["page_numbers"]),
                         "chars": len(doc), "n_pages": len(pages(doc)), "question": q["question"],
                         "gold": q["answer"]})
            want -= 1
    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(rows).to_csv(f"{OUT}/subset.csv", index=False)
    return rows


def build(arm, row, doc):
    f = dict(company=row["company"], year=row["year"], q=row["question"])
    if arm == "closed":
        return P_CLOSED.format(**f), None, None
    if arm == "full":
        return P_FULL.format(doc=doc, **f), None, None
    if arm == "rag":
        pg = pages(doc)
        top = dq.bm25_top([t for _, t in pg], row["question"], k=TOPK)
        return (P_RAG.format(k=len(top), passages="\n\n---\n\n".join(pg[i][1] for i in top), **f), None,
                [pg[i][0] for i in top])
    if arm == "agent":
        return P_AGENT.format(n=len(doc), pages=len(pages(doc)), **f), {"report.md": doc}, None
    raise ValueError(arm)


def run(arm, workers, limit=None):
    sub = pd.read_csv(f"{OUT}/subset.csv", dtype={"id": str, "year": str}).to_dict("records")[:limit]
    out_dir = f"{OUT}/{arm}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["id"]] = r
    flags = dq.AGENT_FLAGS if arm == "agent" else llm.OFFLINE

    def one(row):
        prompt, files, shown = build(arm, row, report_text(row["company"], row["year"]))
        rec = {"id": row["id"], "arm": arm, "gold": row["gold"], "prompt_chars": len(prompt), "pages_shown": shown}
        for attempt in (1, 2):
            try:
                ev, err = dq.call(prompt, f"{out_dir}/raw/{row['id']}.jsonl", flags, files)
                v = llm.verify(ev)
            except Exception as ex:
                rec.update(error=repr(ex)[:200], attempt=attempt)
                continue
            js = llm.extract_json(v["answer"]) or {}
            tc = dq.tool_calls(ev)
            rec.update(answer=js.get("answer"), reasoning=js.get("reasoning"), completed=v["completed"],
                       offline_all_pass=v["all_pass"], num_turns=v["num_turns"], cost_usd=v["cost_usd"],
                       input_tokens=v["input_tokens"], output_tokens=v["output_tokens"], duration_ms=v["duration_ms"],
                       served_models=v["served_models"], n_tool_calls=len(tc), tool_calls=tc, attempt=attempt,
                       raw_answer=None if js else (v["answer"][:1500] or err))
            rec.pop("error", None)
            if v["completed"] and js.get("answer") is not None:
                break
        return rec

    todo = [r for r in sub if (done.get(r["id"]) or {}).get("answer") is None]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    with open(path, "w", encoding="utf-8") as fh:
        for r in sub:
            if r["id"] in done:
                fh.write(json.dumps(done[r["id"]], ensure_ascii=False) + "\n")


def tol_match(pred, gold):
    p = score.parse(pred)
    if p is None:
        return False
    return abs(round(p[0], 2) - float(gold)) <= 1e-4 + 1e-3 * abs(float(gold))


def report():
    sub = pd.read_csv(f"{OUT}/subset.csv", dtype={"id": str, "year": str}).set_index("id")
    ok, rows = {}, []
    for arm in ARMS:
        p = f"{OUT}/{arm}/preds.jsonl"
        if not os.path.exists(p):
            continue
        d = pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")])
        if not len(d):
            continue
        d = d.set_index("id").reindex(sub.index)
        d = d[d.arm.notna()]
        gold = sub.gold[d.index]
        s = np.array([tol_match(a, g) for a, g in zip(d.answer, gold)], dtype=int)
        le = np.array([score.match(a, f"{g:.2f}") for a, g in zip(d.answer, gold)], dtype=int)
        ok[arm] = pd.Series(s, index=d.index)
        st = sub.stratum[d.index].values
        rows.append({"arm": arm, "n": len(d), "answered": int(d.answer.notna().sum()), "acc_tol": s.mean(),
                     "acc_lenient": le.mean(),
                     **{f"acc_{k.split(' ')[0]}": s[st == k].mean() for k in sorted(set(sub.stratum))},
                     "cost_per_q": d.cost_usd.mean(), "input_tokens": d.input_tokens.mean(),
                     "turns": d.num_turns.mean(), "tool_calls": d.n_tool_calls.mean(),
                     "seconds": d.duration_ms.mean() / 1000, "total_cost": d.cost_usd.sum()})
        if arm == "rag":
            rec = [len(set(json.loads(e)) & set(s_ or [])) / len(json.loads(e))
                   for e, s_ in zip(sub.evidence_pages[d.index], d.pages_shown)]
            rows[-1]["evidence_page_recall"] = float(np.mean(rec))
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    t = pd.DataFrame(rows)
    t.to_csv(f"{OUT}/tables/arms.csv", index=False)
    pairs = []
    for a, b in [("full", "agent"), ("full", "rag"), ("rag", "agent"), ("closed", "full")]:
        if a in ok and b in ok:
            j = ok[a].index.intersection(ok[b].index)
            n01, n10, p = dq.mcnemar_exact(ok[a][j].values, ok[b][j].values)
            pairs.append({"comparison": f"{b} vs {a}", "n": len(j), "acc_a": ok[a][j].mean(), "acc_b": ok[b][j].mean(),
                          "diff": ok[b][j].mean() - ok[a][j].mean(), "only_b_right": n01, "only_a_right": n10,
                          "mcnemar_p": p})
    pd.DataFrame(pairs).to_csv(f"{OUT}/tables/paired.csv", index=False)
    pd.DataFrame(ok).join(sub[["gold", "stratum", "span", "chars", "type"]]).to_csv(f"{OUT}/tables/correct.csv")
    pd.set_option("display.width", 250)
    print(t.round(3).to_string(index=False), "\n")
    print(pd.DataFrame(pairs).round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["subset", "run", "report"])
    ap.add_argument("arm", nargs="?")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if a.cmd == "subset":
        r = pd.DataFrame(make_subset(a.n))
        print(len(r), "questions;", r.company.nunique(), "companies")
        print(r.groupby("stratum").agg(n=("id", "size"), chars_mean=("chars", "mean"), chars_max=("chars", "max"),
                                       pages=("n_pages", "mean")).round(0))
        print(r.type.value_counts().to_dict())
    elif a.cmd == "run":
        run(a.arm, a.workers, a.limit)
    else:
        report()
