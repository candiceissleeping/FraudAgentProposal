"""Evaluate audit agent v4 against the other arms of the US fraud pilot on the same cases (descriptive only).

  python -m experiment.audit_v4.evaluate --key <key.csv> --v3 <v3 probs.csv> [--out results/audit_v4/eval16.md]

key.csv: id, cik, label, t, sic2, pair_fraud_cik (results/fraudus/pilot/key.csv on branch claude/edinet-agent-1201).
v3 probs.csv: id, agent_audit, single_5y, agent_5y, name_only (agent_audit_v3/tables/probs.csv on that branch).
AUC counts a tie as one half. Intervals: 2,000 bootstrap draws of whole matched pairs (seed 20261208).
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

from . import agent

DEV = ["c004", "c035", "c011", "c003"]
SEED = 20261208


def auc(y, s):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    gt = (pos[:, None] > neg[None, :]).sum()
    eq = (pos[:, None] == neg[None, :]).sum()
    return (gt + 0.5 * eq) / (len(pos) * len(neg))


def boot(d, col, base=None, n=2000):
    rng = np.random.default_rng(SEED)
    pairs = d.pair.unique()
    out = []
    for _ in range(n):
        pick = rng.choice(pairs, len(pairs), replace=True)
        b = pd.concat([d[d.pair == p] for p in pick])
        a = auc(b.label, b[col])
        out.append(a - auc(b.label, b[base]) if base else a)
    return np.nanpercentile(out, [2.5, 97.5])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--v3", required=True)
    ap.add_argument("--out", default="results/audit_v4/eval16.md")
    a = ap.parse_args()
    key = pd.read_csv(a.key)
    v3 = pd.read_csv(a.v3)[["id", "agent_audit", "single_5y", "agent_5y", "name_only"]].rename(
        columns={"agent_audit": "v3"})
    ids = sorted(v3.id)
    s = agent.summary(ids)
    first = {json.loads(l)["id"]: json.loads(l)["prob"] for l in open(agent.FIRST_IMPRESSION, encoding="utf-8")}
    d = key[key.id.isin(ids)][["id", "label", "pair_fraud_cik"]].rename(columns={"pair_fraud_cik": "pair"})
    d = d.merge(v3, on="id").merge(s, on="id", how="left")
    d["single_1y"] = d.id.map(first)
    d = d.rename(columns={"score": "v4_score", "E": "v4_E", "U": "v4_U", "n_flags": "v4_flags",
                          "prob_model": "v4_prob_model"})
    cols = ["v4_score", "v4_E", "v4_U", "v4_flags", "v4_prob_model", "single_1y", "v3", "agent_5y", "single_5y",
            "name_only"]
    lines = ["# v4 on the first 10 pairs: descriptive results", "",
             "Each AUC is on the cases where every arm in the table has a value. Interval = 2,000 bootstrap draws "
             "of matched pairs. Ten pairs or fewer cannot show which arm is ahead (design section 12).", ""]
    for name, sub in (("16 cases (8 pairs, development cases left out)", d[~d.id.isin(DEV)]),
                      ("all cases run (development cases included)", d)):
        sub = sub.dropna(subset=["v4_score"])
        if sub.label.nunique() < 2:
            continue
        lines += [f"## {name}: {len(sub)} cases, {int(sub.label.sum())} fraud", "",
                  "| arm | AUC | 95% interval | difference from single_1y | 95% interval |", "|---|---|---|---|---|"]
        for c in cols:
            x = sub.dropna(subset=[c])
            lo, hi = boot(x, c)
            dl, dh = boot(x, c, "single_1y") if c != "single_1y" else (np.nan, np.nan)
            diff = auc(x.label, x[c]) - auc(x.label, x["single_1y"]) if c != "single_1y" else np.nan
            lines.append(f"| {c} | {auc(x.label, x[c]):.3f} | {lo:.2f} to {hi:.2f} | "
                         f"{'' if np.isnan(diff) else f'{diff:+.3f}'} | "
                         f"{'' if np.isnan(dl) else f'{dl:+.2f} to {dh:+.2f}'} |")
        lines.append("")
    show = d.sort_values(["pair", "label"], ascending=[True, False])[
        ["id", "label", "v4_score", "v4_E", "v4_U", "n_anomalies", "n_triangle", "v4_flags", "single_1y",
         "v4_prob_model", "v3", "agent_5y", "cost_usd"]]
    lines += ["## Per case (sorted by pair; fraud first)", "", show.to_markdown(index=False, floatfmt=".3f"), ""]
    lines.append(f"Cost of v4: total ${d.cost_usd.sum():.2f}, mean ${d.cost_usd.mean():.2f} per case "
                 f"({int(d.cost_usd.notna().sum())} cases).")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    open(a.out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
