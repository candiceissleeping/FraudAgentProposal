"""Score the comment-letter test: how many of the staff's actual comments each method predicted.

Usage: python score.py <run_dir> <out_dir>
Reads <run_dir>/<SYMBOL>/result.json (from run_cases.py); writes <out_dir>/<SYMBOL>.json and <out_dir>/summary.md.
"""
import glob
import json
import os
import sys

LABELS = {"LLM": "LLM: one call with the whole 10-K and the earnings press release",
          "AGENT": "AGENT: read/search tools over the same documents plus earlier comment letters to other companies",
          "NAME": "NAME: one call with only the company's name, industry and 10-K filing date"}


def hits(r, m, level, k=10):
    """Actual comments matched at `level` or better by one of the first k predictions; and the predictions that did so."""
    n, matched, used = r["case"]["n_comments"], 0, set()
    for x in r["judged"][m]["matches"][:n]:
        ranks = [p["rank"] for p in x.get("predicted", []) if p.get("level", 0) >= level and 1 <= p.get("rank", 0) <= k]
        matched += bool(ranks)
        used.update(ranks)
    return matched, len(used)


def main(run_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(run_dir, "*", "result.json")))]
    methods = [m for m in LABELS if all(m in r["judged"] for r in runs)]
    total = sum(r["case"]["n_comments"] for r in runs)
    L = ["# Small test: predicting SEC staff comments on Form 10-K\n",
         f"{len(runs)} first-round comment letters (2025 or later, 10-K only, 2 to 5 comments, non-financial), chosen with a "
         f"fixed random seed; {total} actual comments in all. Each method predicts at most 10 comments; a model judge matches "
         "them to the comments actually issued. One run per method; the judge's decisions have not been checked by a person.\n",
         "Methods:\n"] + [f"- {LABELS[m]}" for m in methods]
    L.append("\n## Actual comments predicted, per company\n\nSpecific match = same disclosure and same request. "
             "Each cell: specific / specific or partial.\n")
    L.append("| Company | Letter date | Actual comments | 10-K words | " + " | ".join(methods) + " |\n|---|---|---:|---:|"
             + "---:|" * len(methods))
    for r in runs:
        c = r["case"]
        L.append(f"| {c['company']} ({c['symbol']}) | {c['letter_date']} | {c['n_comments']} | {c['tenk_words']:,} | "
                 + " | ".join(f"{hits(r, m, 2)[0]} / {hits(r, m, 1)[0]}" for m in methods) + " |")
    L.append("\n## Totals\n\n| Method | Specific | Specific or partial | Specific, first 5 predictions only | Predictions made "
             "| Predictions with a specific match |\n|---|---:|---:|---:|---:|---:|")
    for m in methods:
        L.append(f"| {m} | {sum(hits(r, m, 2)[0] for r in runs)} of {total} | {sum(hits(r, m, 1)[0] for r in runs)} of {total} "
                 f"| {sum(hits(r, m, 2, 5)[0] for r in runs)} of {total} | {sum(len(r['predictions'][m]) for r in runs)} "
                 f"| {sum(hits(r, m, 2)[1] for r in runs)} |")
    L.append("\nOne prediction can match more than one actual comment when it bundles several requests.\n")
    if any("agent_tool_calls" in r for r in runs):
        L.append("AGENT tool calls and precedent letters available, per company: " + "; ".join(
            f"{r['case']['symbol']} {r['agent_tool_calls']} and {r['library']['precedent_letters']}" for r in runs if "library" in r) + ".\n")
    open(os.path.join(out_dir, "summary.md"), "w").write("\n".join(L))
    for r in runs:
        json.dump(r, open(os.path.join(out_dir, r["case"]["symbol"] + ".json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:])
