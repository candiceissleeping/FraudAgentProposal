"""Pilot analysis on the TRAIN subset: writes the tables used in reports/edinet-agent-pilot-train.md.

  python -m experiment.edinet.analyze        -> results/edinet/pilot/tables/*.csv and a printed summary

Per condition the score of a document is the mean of the model's `prob` over the available runs (3 planned).
Comparisons against the single-prompt baseline b0 are paired on the same 100 documents: company-clustered
bootstrap (here one document per company, so it equals a document bootstrap) and DeLong's test.
With 100 documents these tests can only show large differences; the pilot is for direction, not for claims.
"""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats as sps

from . import stats
from .pilot import OUT

CONDS = ["b0", "b0_tables", "e1", "e2", "n1"]
NAMES = {"b0": "B0 single prompt, paper's instruction, all inputs",
         "b0_tables": "B0-tables: paper's instruction, tables only (no text)",
         "e1": "E1 extraction: tables + 18 narrative sections (66% of text)",
         "e2": "E2 extraction: tables + 8 sections picked by a text probe (24% of text)",
         "n1": "N1 numeric: computed indicators + instruction no longer says 'numbers are verified'"}


def runs(cond):
    out = {}
    for r in (1, 2, 3):
        p = f"{OUT}/{cond}_r{r}/preds.jsonl"
        if os.path.exists(p):
            d = pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")])
            if len(d):
                out[r] = d.set_index("doc_id")
    return out


def main():
    sub = pd.read_csv(f"{OUT}/subset.csv").set_index("doc_id")
    y, fy = sub.label.values, sub.fy.values
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    score, rows_run, rows_cond = {}, [], []
    for c in CONDS:
        rs = {r: d.reindex(sub.index) for r, d in runs(c).items() if len(d) == len(sub)}
        if not rs:
            continue
        probs = pd.DataFrame({r: pd.to_numeric(d.prob, errors="coerce") for r, d in rs.items()})
        preds = pd.DataFrame({r: pd.to_numeric(d.prediction, errors="coerce") for r, d in rs.items()})
        for r, d in rs.items():
            rows_run.append({"condition": c, "run": r, "parsed": int(probs[r].notna().sum()),
                             "offline_checks_pass": int(d.all_pass.sum()),
                             "auc": stats.auc(y, probs[r].fillna(probs[r].mean())),
                             "mcc": stats.mcc(y, preds[r].fillna(0)), "pred_fraud_share": float(preds[r].mean()),
                             "cost_usd": float(d.cost_usd.sum()), "mean_input_tokens": float(d.input_tokens.mean()),
                             "mean_seconds": float(d.duration_ms.mean() / 1000)})
        s = probs.mean(axis=1).values
        score[c] = s
        ci = stats.cluster_boot(y, s, groups=sub.edinet_code.values, B=4000, seed=1)
        aucs = [stats.auc(y, probs[r]) for r in probs]
        rows_cond.append({"condition": NAMES[c], "key": c, "runs": probs.shape[1],
                          "auc_single_runs": " / ".join(f"{a:.3f}" for a in aucs),
                          "auc_mean_prob": stats.auc(y, s), "ci_lo": ci["lo"], "ci_hi": ci["hi"],
                          "auc_within_year": stats.stratified_auc(y, s, fy),
                          "mcc_mean": float(np.mean([stats.mcc(y, preds[r].fillna(0)) for r in preds])),
                          "pred_fraud_share": float(preds.mean().mean()),
                          "mean_prob_fraud": float(s[y == 1].mean()), "mean_prob_nonfraud": float(s[y == 0].mean()),
                          "first_run_cost_per_doc": float(rs[min(rs)].cost_usd.mean()),
                          "repeat_run_cost_per_doc": float(np.mean([rs[r].cost_usd.mean() for r in rs if r != min(rs)]))
                          if len(rs) > 1 else np.nan,
                          "mean_input_tokens": float(rs[min(rs)].input_tokens.mean())})
    pd.DataFrame(rows_run).to_csv(f"{OUT}/tables/runs.csv", index=False)
    cond = pd.DataFrame(rows_cond)

    # run-to-run noise of the baseline
    b = runs("b0")
    pb = pd.DataFrame({r: d.reindex(sub.index).prob.astype(float) for r, d in b.items()})
    noise = {"auc_min": min(stats.auc(y, pb[r]) for r in pb), "auc_max": max(stats.auc(y, pb[r]) for r in pb),
             "auc_sd_over_runs": float(np.std([stats.auc(y, pb[r]) for r in pb], ddof=1)),
             "mean_spearman_between_runs": float(np.mean([sps.spearmanr(pb[a], pb[c])[0]
                                                          for a in pb for c in pb if a < c])),
             "share_docs_same_prediction_all_runs": float(
                 (pd.DataFrame({r: d.reindex(sub.index).prediction for r, d in b.items()}).nunique(axis=1) == 1).mean())}
    pd.DataFrame([noise]).to_csv(f"{OUT}/tables/baseline_noise.csv", index=False)

    # paired comparisons against b0
    comp = []
    for c in CONDS[1:]:
        if c not in score:
            continue
        bt = stats.cluster_boot(y, score["b0"], score[c], sub.edinet_code.values, B=4000, seed=2)
        dl = stats.delong_paired(y, score["b0"], score[c])
        comp.append({"comparison": f"{c} vs b0", "auc_b0": bt["auc1"], "auc_cond": bt["auc2"], "diff": bt["diff"],
                     "boot_lo": bt["lo"], "boot_hi": bt["hi"], "boot_p": bt["p"], "delong_p": dl[5],
                     "spearman_with_b0": float(sps.spearmanr(score["b0"], score[c])[0])})
    comp = pd.DataFrame(comp)

    # classical scores on the same documents (out-of-fold: the model never saw the document's company)
    oof = pd.read_csv("results/edinet/numeric/oof_scores.csv").set_index("doc_id").reindex(sub.index)
    txt = pd.read_csv("results/edinet/sections/text_oof.csv").set_index("doc_id").reindex(sub.index) \
        if os.path.exists("results/edinet/sections/text_oof.csv") else None
    cl = {"calendar + size (logistic)": oof.calendar_size_oof.values,
          "paper's Summary columns (random forest)": oof.summary_rf_oof.values,
          "engineered indicators, no size (random forest)": oof.numeric_rf_oof.values}
    if txt is not None:
        cl["bag-of-characters text model, all sections"] = txt.text_all_oof.values
    rk = lambda v: sps.rankdata(v) / len(v)
    fus = {"B0 + Summary random forest (mean of ranks)": (rk(score["b0"]) + rk(oof.summary_rf_oof.values)) / 2,
           "B0 + engineered indicators RF (mean of ranks)": (rk(score["b0"]) + rk(oof.numeric_rf_oof.values)) / 2}
    if "n1" in score:
        fus["N1 + Summary random forest (mean of ranks)"] = (rk(score["n1"]) + rk(oof.summary_rf_oof.values)) / 2
    other = []
    for name, s in {**cl, **fus}.items():
        bt = stats.cluster_boot(y, score["b0"], s, sub.edinet_code.values, B=4000, seed=3)
        other.append({"scorer": name, "auc": bt["auc2"], "auc_within_year": stats.stratified_auc(y, s, fy),
                      "diff_vs_b0": bt["diff"], "boot_lo": bt["lo"], "boot_hi": bt["hi"], "boot_p": bt["p"],
                      "spearman_with_b0": float(sps.spearmanr(score["b0"], s)[0])})
    other = pd.DataFrame(other)

    # stricter labels (Yano & Ogawa 2026): drop fraud-labelled documents they classify as error / other correction
    strict = None
    bl = "data/edinet_bench/yano_bench_labels.parquet"
    if os.path.exists(bl):
        e = pd.read_parquet(bl).set_index("doc_id").reindex(sub.index).is_error.values
        keep = ~((y == 1) & (e == 1))
        strict = pd.DataFrame([{"condition": c, "n_docs": int(keep.sum()), "n_fraud": int(y[keep].sum()),
                                "auc_all_labels": stats.auc(y, score[c]),
                                "auc_strict_labels": stats.auc(y[keep], score[c][keep])} for c in score])
        strict.to_csv(f"{OUT}/tables/strict_labels.csv", index=False)

    cond.to_csv(f"{OUT}/tables/conditions.csv", index=False)
    comp.to_csv(f"{OUT}/tables/paired_vs_b0.csv", index=False)
    other.to_csv(f"{OUT}/tables/classical_and_fusion.csv", index=False)
    pd.DataFrame({"doc_id": sub.index, "label": y, **{f"prob_{c}": score[c] for c in score}}).to_csv(
        f"{OUT}/tables/scores.csv", index=False)
    pd.set_option("display.width", 250)
    for t in (pd.DataFrame(rows_run), cond.drop(columns=["condition"]), pd.DataFrame([noise]), comp, other, strict):
        if t is not None:
            print(t.round(3).to_string(index=False), "\n")


if __name__ == "__main__":
    main()
