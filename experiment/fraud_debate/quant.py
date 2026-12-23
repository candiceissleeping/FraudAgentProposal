"""FraudDebate-Agent (Yue et al. 2026, Mathematics 14(15):2695) replication, part 1: Quantitative Analyst.

Paper: XGBoost (+Platt scaling) on 28 raw Compustat items + 14 ratios from the Bao et al. (2020) panel;
train FY1993-1999, validate FY2000-2002, test FY2003-2008. Paper reports XGBoost test AUC 0.738.

Here: same features and split on the public Bao panel (JarFraud/FraudDetection data_FraudDetection_JAR2020.csv),
then score our Bao matched pairs (results/fraud_debate/bao_pairs_gvkey.csv): pair right if fraud firm's score > control's.
Variant "isolated": drop every row of the test-pair firms from training (firm-isolated, as in Dzuyo et al. 2026).

  python3 -m experiment.fraud_debate.quant <path/to/data_FraudDetection_JAR2020.csv>
"""
import csv
import sys

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import roc_auc_score

RAW = "act ap at ceq che cogs csho dlc dltis dltt dp ib invt ivao ivst lct lt ni ppegt pstk re rect sale sstk txp txt xint prcc_f".split()
RATIO = "dch_wc ch_rsst dch_rec dch_inv soft_assets ch_cs ch_cm ch_roa issue bm dpi reoa EBIT ch_fcf".split()
FEAT = RAW + RATIO
PAIRS = "results/fraud_debate/bao_pairs_gvkey.csv"
OUT = "results/fraud_debate/quant_pairs.csv"


def fit(train, val, seed):
    spw = (train.misstate == 0).sum() / max(1, (train.misstate == 1).sum())
    m = xgb.XGBClassifier(n_estimators=400, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
                          scale_pos_weight=spw, eval_metric="auc", random_state=seed, n_jobs=4)
    m.fit(train[FEAT], train.misstate)
    cal = CalibratedClassifierCV(m, method="sigmoid", cv="prefit") if hasattr(CalibratedClassifierCV, "fit") else None
    try:
        cal.fit(val[FEAT], val.misstate)
        return cal
    except Exception:
        from sklearn.frozen import FrozenEstimator
        cal = CalibratedClassifierCV(FrozenEstimator(m), method="sigmoid")
        cal.fit(val[FEAT], val.misstate)
        return cal


def main(path):
    d = pd.read_csv(path)
    d["gvkey"] = d.gvkey.astype(str)
    d[FEAT] = d[FEAT].replace([np.inf, -np.inf], np.nan)
    pairs = list(csv.DictReader(open(PAIRS)))
    test_g = {p["fraud_gvkey"] for p in pairs} | {p["control_gvkey"] for p in pairs}
    tr = d[(d.fyear >= 1993) & (d.fyear <= 1999)]
    va = d[(d.fyear >= 2000) & (d.fyear <= 2002)]
    te = d[(d.fyear >= 2003) & (d.fyear <= 2008)]
    rows = []
    summary = []
    for variant in ("paper_split", "isolated"):
        trv, vav = (tr, va) if variant == "paper_split" else (tr[~tr.gvkey.isin(test_g)], va[~va.gvkey.isin(test_g)])
        aucs, scores = [], []
        for seed in range(5):
            m = fit(trv, vav, seed)
            aucs.append(roc_auc_score(te.misstate, m.predict_proba(te[FEAT])[:, 1]))
            s = {}
            for p in pairs:
                for role in ("fraud", "control"):
                    r = d[(d.gvkey == p[role + "_gvkey"]) & (d.fyear == int(p["t"]))]
                    s[(p["pair"], role)] = float(m.predict_proba(r[FEAT])[:, 1][0])
            scores.append(s)
        right = 0.0
        for p in pairs:
            f = np.mean([s[(p["pair"], "fraud")] for s in scores])
            c = np.mean([s[(p["pair"], "control")] for s in scores])
            ok = 1.0 if f > c else (0.5 if f == c else 0.0)
            right += ok
            rows.append({"variant": variant, "pair": p["pair"], "fraud": p["fraud_name"], "control": p["control_name"],
                         "p_fraud": round(f, 4), "p_control": round(c, 4), "quant_ok": ok})
        summary.append((variant, np.mean(aucs), np.std(aucs), right, len(pairs)))
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for v, a, sd, r, n in summary:
        print(f"{v}: test FY2003-08 AUC {a:.3f} (sd {sd:.3f}, 5 seeds); pairs right {r}/{n}")


if __name__ == "__main__":
    main(sys.argv[1])
