"""Summarise the source labels written by classify_sources.py.

Usage: python summarize.py <calls_dir> <run_dir> <out_dir>
Writes <out_dir>/summary.md and <out_dir>/labels.csv (no transcript text) and <run_dir>/review.md (with question
text, for manual checking; keep out of git).
"""
import collections
import csv
import glob
import json
import os
import sys

SRC = {"R": "R today's prepared remarks", "Q": "Q earlier in this Q&A", "P": "P company's earlier disclosures",
       "E": "E outside the company", "A": "A standing question or analyst's own view"}


def load(run_dir, p):
    return {os.path.basename(f): json.load(open(f)) for f in sorted(glob.glob(os.path.join(run_dir, p, "*.json")))
            if not os.path.basename(f).startswith("raw_")}


def main(calls_dir, run_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    p1, p2 = load(run_dir, "p1"), load(run_dir, "p2")
    calls = {os.path.basename(f): json.load(open(f)) for f in glob.glob(os.path.join(calls_dir, "*.json"))}
    rows = [dict(r, symbol=d["symbol"], date=d["date"]) for d in p1.values() for r in d["rows"]]
    syms = sorted({r["symbol"] for r in rows})
    L = ["# Where analysts' questions come from\n",
         f"Calls: {len(p1)} ({', '.join(syms)}; the four most recent calls of each in the dataset). "
         f"Analyst question turns: {sum(len(c['questions']) for c in calls.values())}. "
         f"Separate questions after splitting multi-part turns: {len(rows)}. Labels are from one model pass; "
         "a second pass is used only to measure agreement.\n"]

    def table(title, key, keys):
        L.append(f"\n## {title}\n\n| | " + " | ".join(keys) + " | Total |\n|---|" + "---|" * (len(keys) + 1))
        for code, name in SRC.items():
            c = [sum(r["primary"] == code and key(r) == k for r in rows) for k in keys]
            n = [sum(key(r) == k for r in rows) for k in keys]
            L.append(f"| {name} | " + " | ".join(f"{a} ({a / b:.0%})" if b else "0" for a, b in zip(c, n))
                     + f" | {sum(c)} ({sum(c) / len(rows):.0%}) |")
        n = [sum(key(r) == k for r in rows) for k in keys]
        L.append("| Questions | " + " | ".join(map(str, n)) + f" | {len(rows)} |")
        ro = [sum(bool(r["remarks_only"]) and key(r) == k for r in rows) for k in keys]
        L.append("| Could be asked from the remarks alone | " + " | ".join(f"{a} ({a / b:.0%})" if b else "0" for a, b in zip(ro, n))
                 + f" | {sum(ro)} ({sum(ro) / len(rows):.0%}) |")

    table("Primary source, by company", lambda r: r["symbol"], syms)
    table("Primary source, by type of turn", lambda r: r["kind"], ["first", "follow_up"])
    third = lambda r: ["first third", "middle third", "last third"][min(2, 3 * (r["order"] - 1) // max(
        q["order"] for q in calls[f"{r['symbol']}_{r['date']}.json"]["questions"]))]
    table("Primary source, by position of the analyst in the queue", third, ["first third", "middle third", "last third"])

    L.append("\n## Any use of each source (a question can draw on several)\n\n| | " + " | ".join(syms) + " | Total |\n|---|"
             + "---|" * (len(syms) + 1))
    for code, name in SRC.items():
        c = [sum(code in (r["sources"] or []) and r["symbol"] == s for r in rows) for s in syms]
        n = [sum(r["symbol"] == s for r in rows) for s in syms]
        L.append(f"| {name} | " + " | ".join(f"{a} ({a / b:.0%})" for a, b in zip(c, n)) + f" | {sum(c)} ({sum(c) / len(rows):.0%}) |")

    ver = [r for r in rows if r["anchor_verified"] is not None]
    L.append(f"\n## Checks\n\n- Quoted anchors found word for word in the transcript: {sum(r['anchor_verified'] for r in ver)} of "
             f"{len(ver)} questions labelled R or Q.")
    covered = sum(len({r['question'] for r in d['rows']}) for d in p1.values())
    L.append(f"- Question turns that received a label: {covered} of {sum(d['n_question_turns'] for d in p1.values())}.")
    if p2:
        same = both = same_ro = 0
        for name, d in p1.items():
            t1, t2 = collections.defaultdict(list), collections.defaultdict(list)
            for r in d["rows"]:
                t1[r["question"]].append(r)
            for r in p2[name]["rows"]:
                t2[r["question"]].append(r)
            for q in set(t1) & set(t2):
                both += 1
                same += t1[q][0]["primary"] == t2[q][0]["primary"]
                same_ro += all(r["remarks_only"] for r in t1[q]) == all(r["remarks_only"] for r in t2[q])
        L.append(f"- Agreement between two passes, per question turn: primary source of the first question {same} of {both} "
                 f"({same / both:.0%}); remarks-alone flag {same_ro} of {both} ({same_ro / both:.0%}).")
    open(os.path.join(out_dir, "summary.md"), "w").write("\n".join(L) + "\n")
    cols = ["symbol", "date", "question", "part", "order", "kind", "primary", "sources", "remarks_only", "anchor_verified"]
    with open(os.path.join(out_dir, "labels.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, sources="".join(r["sources"] or [])))
    R = ["# 逐題檢查用：問題來源分類\n"]
    for name, d in sorted(p1.items()):
        text = {q["id"]: q["text"] for q in calls[name]["questions"]}
        R.append(f"\n## {d['symbol']} {d['date']}\n")
        seen = set()
        for r in d["rows"]:
            if r["question"] not in seen:
                seen.add(r["question"])
                R.append(f"\n**Q{r['question']} {r['analyst']}（{r['firm']}，{r['kind']}）** {text[r['question']]}\n")
            R.append(f"- 第 {r['part']} 小題：{r['summary']}\n  - 主要來源 {r['primary']}；全部來源 {'+'.join(r['sources'] or [])}；"
                     f"只靠開場可問：{'是' if r['remarks_only'] else '否'}\n  - 引文：{r['anchor']}（核對：{r['anchor_verified']}）\n  - 外部或先前事件：{r['what']}")
    open(os.path.join(run_dir, "review.md"), "w").write("\n".join(R) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:])
