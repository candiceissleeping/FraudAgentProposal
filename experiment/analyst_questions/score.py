"""Score the pilot: share of actual first questions matched by each method's predictions.

Usage: python score.py <run_dir> <out_dir>
Writes summary.md, per_call.csv and review_sample.md (judge decisions for manual checking) to <out_dir>.
"""
import csv
import glob
import json
import os
import random
import statistics as st
import sys

LABELS = {"A": "A repeat previous quarters", "B": "B model, press release only",
          "C": "C model, everything in one prompt", "D": "D four-step pipeline",
          "L1": "L1 prepared remarks only", "L2": "L2 + press release",
          "L3": "L3 + previous Q&A, one prompt", "L4": "L4 same inputs, four steps",
          "AG": "AG simple agent searching a local library",
          "AG2": "AG2 agent required to research other companies",
          "L1S": "L1S prepared remarks + consensus surprise note",
          "L1R": "L1R prepared remarks only, second run",
          "L1J": "L1J first-run L1 predictions, judged a second time"}
PAIRS = {"A": (("D", "C"), ("C", "B"), ("D", "B"), ("B", "A"), ("D", "A")),
         "L1": (("L4", "L3"), ("L3", "L2"), ("L2", "L1"), ("L4", "L1"), ("AG", "L1"), ("AG", "L3"), ("AG", "L4"), ("AG2", "L1"), ("AG2", "AG"),
                ("L1S", "L1"), ("L1R", "L1"), ("L1S", "L1R"))}


def per_call(r, m, k=15, level=2):
    n = len(r["actual"])
    hit_actual, hit_pred = 0, set()
    for x in r["judged"][m]["matches"][:n]:
        ranks = [p["rank"] for p in x.get("predicted", []) if p.get("level", 0) >= level and 1 <= p.get("rank", 0) <= k]
        hit_actual += bool(ranks)
        hit_pred.update(ranks)
    n_pred = min(k, len(r["predictions"][m]))
    return hit_actual / n, (len(hit_pred) / n_pred if n_pred else 0.0), hit_actual, n


def boot(diffs, reps=10000, seed=1):
    rng = random.Random(seed)
    means = sorted(st.mean(rng.choices(diffs, k=len(diffs))) for _ in range(reps))
    return means[int(0.025 * reps)], means[int(0.975 * reps)]


def main(run_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(run_dir, "*", "result.json")))]
    n_q = sum(len(r["actual"]) for r in runs)
    METHODS = {m: LABELS.get(m, f"{m} prepared remarks only, repeat run") for m in runs[0]["predictions"] if all(m in r["predictions"] for r in runs)}
    first = next(iter(METHODS))
    L = [f"# Pilot results\n\nCalls: {len(runs)}. Actual first questions: {n_q}. Each method predicts up to 15 questions.\n"]
    rows = []
    for level, name in ((2, "Specific match"), (1, "Topic match or better")):
        L.append(f"\n## {name}\n\n| Method | Recall@15 (mean over calls) | Pooled recall | Recall@10 | Recall@5 | Precision@15 |\n|---|---|---|---|---|---|")
        for m, label in METHODS.items():
            pc = [per_call(r, m, 15, level) for r in runs]
            r10 = st.mean(per_call(r, m, 10, level)[0] for r in runs)
            r5 = st.mean(per_call(r, m, 5, level)[0] for r in runs)
            L.append(f"| {label} | {st.mean(p[0] for p in pc):.1%} | {sum(p[2] for p in pc)}/{n_q} = {sum(p[2] for p in pc) / n_q:.1%} "
                     f"| {r10:.1%} | {r5:.1%} | {st.mean(p[1] for p in pc):.1%} |")
        L.append("\n| Comparison (recall@15) | Mean difference | 95% bootstrap interval | Calls won / tied / lost |\n|---|---|---|---|")
        for a, b in PAIRS[first]:
            if a not in METHODS or b not in METHODS:
                continue
            d = [per_call(r, a, 15, level)[0] - per_call(r, b, 15, level)[0] for r in runs]
            lo, hi = boot(d) if len(d) > 1 else (float("nan"),) * 2
            L.append(f"| {a} minus {b} | {st.mean(d):+.1%} | {lo:+.1%} to {hi:+.1%} | {sum(x > 0 for x in d)} / {sum(x == 0 for x in d)} / {sum(x < 0 for x in d)} |")
    for r in runs:
        row = {"symbol": r["target"]["symbol"], "date": r["target"]["date"], "n_actual": len(r["actual"])}
        for m in METHODS:
            row[f"{m}_specific"] = round(per_call(r, m, 15, 2)[0], 3)
            row[f"{m}_topic"] = round(per_call(r, m, 15, 1)[0], 3)
        rows.append(row)
    costs = [json.load(open(f)) for f in glob.glob(os.path.join(run_dir, "*", "gen_*.json")) + glob.glob(os.path.join(run_dir, "*", "judge_*.json"))]
    L.append(f"\n## Run\n\nModel calls: {len(costs)}. Reported cost: ${sum(c['cost_usd'] or 0 for c in costs):.0f}. "
             f"Input tokens: {sum(c.get('input_tokens', 0) for c in costs):,}. Models: {sorted({m for c in costs for m in c['models']})}.\n")
    L.append("Mean prompt length in words: " + "; ".join(
        f"{k} {st.mean(r['prompt_words'][k] for r in runs):,.0f}" for k in runs[0]["prompt_words"]) + ".\n")
    syms = [r["target"]["symbol"] for r in runs]
    L.append("\n## Specific matches per company (count of actual questions matched)\n\n| Method | " + " | ".join(syms)
             + " | Total |\n|---|" + "---:|" * (len(syms) + 1))
    L.append("| Actual questions | " + " | ".join(str(len(r["actual"])) for r in runs) + f" | {n_q} |")
    for m, label in METHODS.items():
        hits = [per_call(r, m, 15, 2)[2] for r in runs]
        L.append(f"| {label} | " + " | ".join(map(str, hits)) + f" | {sum(hits)} |")
    open(os.path.join(out_dir, "summary.md"), "w").write("\n".join(L) + "\n")
    with open(os.path.join(out_dir, "per_call.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    # Review sample: judge decisions for a person to check, balanced over verdicts.
    rng = random.Random(7)
    pool = {2: [], 1: [], 0: []}
    for r in runs:
        for m in [k for k in METHODS if k != "A"]:
            preds = {p["rank"]: p["question"] for p in r["predictions"][m]}
            for i, x in enumerate(r["judged"][m]["matches"][: len(r["actual"])]):
                best = max(x.get("predicted", []), key=lambda p: p.get("level", 0), default=None)
                lvl = best["level"] if best else 0
                pool[lvl].append((r["target"]["symbol"], m, r["actual"][i], preds.get(best["rank"]) if best else None,
                                  [p["question"] for p in r["predictions"][m]]))
    R = ["# Judge decisions for manual checking\n",
         "For each item, decide yourself: 2 = same subject and same angle, 1 = same subject but different angle, 0 = no match.\n"]
    picks = [(lvl, it) for lvl, k in ((2, 20), (1, 15), (0, 15)) for it in rng.sample(pool[lvl], min(k, len(pool[lvl])))]
    rng.shuffle(picks)
    for n, (lvl, (sym, m, a, pred, allp)) in enumerate(picks, 1):
        R.append(f"\n## {n}. {sym}\n\n**Actual ({a['name']}, {a['firm']}):** {a['first_question']}\n")
        if pred:
            R.append(f"**Best predicted match:** {pred}\n")
        else:
            R.append("**Judge found no match among these predictions:**\n" + "".join(f"\n- {q}" for q in allp) + "\n")
        R.append(f"**Judge's level:** {lvl}　　**Your level:** ____\n")
    open(os.path.join(out_dir, "review_sample.md"), "w").write("\n".join(R))
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:])
