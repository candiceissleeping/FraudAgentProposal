"""Pilot on cross-document questions (see build.py): 8 to 12 annual reports per question, about 1.9 million tokens,
so the reports cannot all be put into one prompt.

  python -m experiment.crossdoc.pilot run <closed|rag|agent> [--workers 4] [--limit N] [--family peer|restate]
  python -m experiment.crossdoc.pilot report

Arms (same model and system prompt as the other pilots, one run each):
  closed  question only
  rag     for every report, the 3 pages a keyword search (BM25) ranks highest for the item asked; all those pages
          in one prompt, no tools
  agent   all the reports as files; the model may search and read them and run python3 (the minimal agent)
  full_trunc  single prompt holding as many whole reports as fit (about 0.8 million tokens); the rest are left out.
              Run on a few questions only, because each call is expensive.
"""
import argparse
import concurrent.futures as cf
import json
import os

import numpy as np
import pandas as pd

from ..docfinqa import pilot as dq
from ..edinet import llm
from ..finlongdocqa import pilot as fl
from . import build

OUT = build.OUT
PAGES_PER_REPORT = 3
TRUNC_CHARS = 2_200_000   # about 0.8 million tokens; a prompt with all the reports is rejected as too long
ARMS = ["closed", "full_trunc", "rag", "agent"]

FMT = {"peer": ('Respond with a JSON object in a ```json block with three keys: "reasoning" (brief: each company\'s '
                'two figures and ratio), "ticker" (the company with the highest ratio) and "answer" (that ratio in '
                'percent, rounded to two decimal places, number only).'),
       "restate": ('Respond with a JSON object in a ```json block with two keys: "reasoning" (brief: each company\'s '
                   'two figures) and "differing" (a list with one object per company whose two figures differ, each '
                   'with "ticker" and "difference_millions"; an empty list if none differ).')}
P_CLOSED = ("{q}\n\nThe annual reports are NOT provided. Answer from what you know; if you cannot know, give your best "
            "guess.\n\n{fmt}")
P_RAG = ("{q}\n\nBelow are pages from the annual reports (SEC Form 10-K) concerned: for each report, the "
         "{k} pages a keyword search judged most relevant. The rest of each report is not shown.\n\n{passages}\n\n"
         "Question again: {q}\n\n{fmt}")
P_TRUNC = ("{q}\n\nBelow are the annual reports (SEC Form 10-K) concerned. Only {n} of the {total} reports fit in "
           "this prompt; the others are not shown. Answer as well as you can.\n\n{passages}\n\n"
           "Question again: {q}\n\n{fmt}")
P_AGENT = ("{q}\n\nThe annual reports (SEC Form 10-K) concerned are files in the current directory, named "
           "<TICKER>_FY<year>.md: {files}. Each is long (hundreds of thousands of characters, pages marked by "
           "'# Page N' headings) - far too long to read in full. Use Grep and Read to find the figures, and run "
           "python3 (Bash tool) for any arithmetic. Do not use any other source.\n\nWhen you are done, {fmt}")


def questions(family=None):
    qs = [json.loads(l) for l in open(f"{OUT}/questions.jsonl", encoding="utf-8")]
    return [q for q in qs if family in (None, q["family"])]


def query(q):
    if q["family"] == "peer":
        return f"consolidated balance sheets total assets {build.PEER_ITEMS[q['item']]}"
    if q["item"] == "total assets":
        return "consolidated balance sheets total assets"
    return f"consolidated statements of income operations {build.RESTATE_ITEMS[q['item']][1]}"


def fname(t, y):
    return f"{t}_FY{y}.md"


def build_prompt(arm, q):
    fmt = FMT[q["family"]]
    if arm == "closed":
        return P_CLOSED.format(q=q["question"], fmt=fmt), None
    docs = {fname(t, y): fl.report_text(t, y) for t, y in q["files"]}
    if arm == "rag":
        parts = []
        for name, doc in docs.items():
            pg = fl.pages(doc)
            top = dq.bm25_top([t for _, t in pg], query(q), k=PAGES_PER_REPORT)
            parts.append(f"<report file=\"{name}\">\n" + "\n\n".join(pg[i][1] for i in top) + "\n</report>")
        return P_RAG.format(q=q["question"], k=PAGES_PER_REPORT, passages="\n\n".join(parts), fmt=fmt), None
    if arm == "agent":
        return P_AGENT.format(q=q["question"], files=", ".join(docs), fmt=fmt[0].lower() + fmt[1:]), docs
    if arm == "full_trunc":  # whole reports, in the listed order, until the prompt budget is used up
        parts, used = [], 0
        for name, doc in docs.items():
            if used + len(doc) > TRUNC_CHARS:
                break
            parts.append(f"<report file=\"{name}\">\n{doc}\n</report>")
            used += len(doc)
        return P_TRUNC.format(q=q["question"], n=len(parts), total=len(docs), passages="\n\n".join(parts),
                              fmt=fmt), None
    raise ValueError(arm)


def run(arm, workers, limit=None, family=None):
    qs = questions(family)[:limit]
    out_dir = f"{OUT}/{arm}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["id"]] = r
    flags = dq.AGENT_FLAGS if arm == "agent" else llm.OFFLINE

    def one(q):
        prompt, files = build_prompt(arm, q)
        rec = {"id": q["id"], "arm": arm, "family": q["family"], "prompt_chars": len(prompt)}
        for attempt in (1, 2):
            try:
                ev, err = dq.call(prompt, f"{out_dir}/raw/{q['id']}.jsonl", flags, files, timeout=2400)
                v = llm.verify(ev)
            except Exception as ex:
                rec.update(error=repr(ex)[:200], attempt=attempt)
                continue
            js = llm.extract_json(v["answer"])
            tc = dq.tool_calls(ev)
            rec.update(parsed=js, completed=v["completed"], num_turns=v["num_turns"], cost_usd=v["cost_usd"],
                       input_tokens=v["input_tokens"], output_tokens=v["output_tokens"], duration_ms=v["duration_ms"],
                       served_models=v["served_models"], n_tool_calls=len(tc), tool_calls=tc, attempt=attempt,
                       raw_answer=None if js else (v["answer"][:1500] or err))
            rec.pop("error", None)
            if v["completed"] and js:
                break
        return rec

    todo = [q for q in qs if not (done.get(q["id"]) or {}).get("parsed")]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    with open(path, "w", encoding="utf-8") as fh:
        for q in questions():
            if q["id"] in done:
                fh.write(json.dumps(done[q["id"]], ensure_ascii=False) + "\n")


def num(x):
    try:
        return float(str(x).replace(",", "").replace("%", "").replace("$", ""))
    except (TypeError, ValueError):
        return None


def score(q, js):
    """-> dict of 0/1 scores. `correct` is the headline: everything asked for is right."""
    js = js if isinstance(js, dict) else {}
    g = q["gold"]
    if q["family"] == "peer":
        t = str(js.get("ticker") or "").strip().upper() == g["ticker"].upper()
        v = num(js.get("answer"))
        val = v is not None and abs(v - g["ratio"]) <= max(0.05, 0.01 * abs(g["ratio"]))
        return {"correct": int(t and val), "ticker_right": int(t), "value_right": int(val)}
    pred = {}
    for d in js.get("differing") or []:
        if isinstance(d, dict) and d.get("ticker"):
            pred[str(d["ticker"]).strip().upper()] = num(d.get("difference_millions"))
    gold = {k.upper(): v for k, v in g["differing"].items()}
    allc = [t.upper() for t in list(g["differing"]) + g["same"]]
    per = np.mean([(c in pred) == (c in gold) for c in allc])
    same_set = set(pred) == set(gold)
    amounts = same_set and all(pred[c] is not None and abs(pred[c] - gold[c]) <= max(0.5, 0.01 * abs(gold[c]))
                               for c in gold)
    return {"correct": int(same_set and amounts), "set_right": int(same_set), "per_company_accuracy": float(per)}


def report():
    qs = {q["id"]: q for q in questions()}
    rows, ok = [], {}
    for arm in ARMS + ["agent2"]:
        p = f"{OUT}/{arm}/preds.jsonl"
        if not os.path.exists(p):
            continue
        recs = [json.loads(l) for l in open(p, encoding="utf-8")]
        for fam in ("peer", "restate"):
            rs = [r for r in recs if r["family"] == fam]
            if not rs:
                continue
            sc = pd.DataFrame([score(qs[r["id"]], r.get("parsed")) for r in rs], index=[r["id"] for r in rs])
            ok[(arm, fam)] = sc.correct
            d = pd.DataFrame(rs)
            rows.append({"family": fam, "arm": arm, "n": len(rs), **sc.mean().round(3).to_dict(),
                         "cost_per_q": d.cost_usd.mean(), "input_tokens": d.input_tokens.mean(),
                         "turns": d.num_turns.mean(), "tool_calls": d.n_tool_calls.mean(),
                         "seconds": d.duration_ms.mean() / 1000, "total_cost": d.cost_usd.sum()})
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    t = pd.DataFrame(rows).sort_values(["family", "arm"])
    t.to_csv(f"{OUT}/tables/arms.csv", index=False)
    pairs = []
    for fam in ("peer", "restate"):
        for a, b in [("rag", "agent"), ("closed", "agent"), ("rag", "agent2"), ("agent", "agent2")]:
            if (a, fam) in ok and (b, fam) in ok:
                j = ok[(a, fam)].index.intersection(ok[(b, fam)].index)
                n01, n10, p = dq.mcnemar_exact(ok[(a, fam)][j].values, ok[(b, fam)][j].values)
                pairs.append({"family": fam, "comparison": f"{b} vs {a}", "n": len(j), "acc_a": ok[(a, fam)][j].mean(),
                              "acc_b": ok[(b, fam)][j].mean(), "only_b_right": n01, "only_a_right": n10,
                              "mcnemar_p": p})
    pd.DataFrame(pairs).to_csv(f"{OUT}/tables/paired.csv", index=False)
    pd.DataFrame({f"{a}_{f}": s for (a, f), s in ok.items()}).to_csv(f"{OUT}/tables/correct.csv")
    pd.set_option("display.width", 250)
    print(t.round(3).to_string(index=False), "\n")
    print(pd.DataFrame(pairs).round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("arm", nargs="?", choices=ARMS)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--family")
    a = ap.parse_args()
    run(a.arm, a.workers, a.limit, a.family) if a.cmd == "run" else report()
