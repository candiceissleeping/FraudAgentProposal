"""FraudDebate-Agent replication on the unpaired FY2010 sample (sonnet_risk_fy2010: 30 random firms + 5 AAER firms
+ 15 same-industry controls), scored firm by firm like the paper.

Same parts as the Bao-pair run, re-trained for test year 2010 with the paper's 7-year train / 3-year calibration layout
and a one-year gap: train FY1999-2005, calibrate FY2006-2008, test FY2010.
Links to the Bao panel (gvkey) come from XBRL / 10-K total assets and sales: results/fraud_debate/fy2010_gvkey.json.

  python3 -m experiment.fraud_debate.fy2010 <bao csv> <AAER_firm_year.csv> <mdna dir 1993-2008> <mdna dir 2009-2010> <rows json>
"""
import csv
import json
import os
import re
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
import xgboost as xgb
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from experiment.fraud_debate.packets import DESC
from experiment.fraud_debate.quant import FEAT, fit

OUT = "results/fraud_debate/fy2010"
TR, VA, TE = (1999, 2005), (2006, 2008), 2010


def quant(path, link, rows):
    d = pd.read_csv(path)
    d["gvkey"] = d.gvkey.astype(str)
    d[FEAT] = d[FEAT].replace([np.inf, -np.inf], np.nan)
    tr = d[(d.fyear >= TR[0]) & (d.fyear <= TR[1])]
    va = d[(d.fyear >= VA[0]) & (d.fyear <= VA[1])]
    te = d[d.fyear == TE]
    res, aucs = {}, []
    for seed in range(5):
        m = fit(tr, va, seed)
        aucs.append(roc_auc_score(te.misstate, m.predict_proba(te[FEAT])[:, 1]))
        for c, g in link.items():
            r = te[te.gvkey == g]
            res.setdefault(c, []).append(float(m.predict_proba(r[FEAT])[:, 1][0]))
        if seed == 0:
            booster = m.calibrated_classifiers_[0].estimator
            booster = getattr(booster, "estimator", booster).get_booster()
            shap = {}
            for c, g in link.items():
                r = te[te.gvkey == g]
                contrib = booster.predict(xgb.DMatrix(r[FEAT]), pred_contribs=True)[0][:-1]
                top = np.argsort(-np.abs(contrib))[:6]
                shap[c] = [{"id": f"Q{i+1}", "feature": FEAT[j], "meaning": DESC[FEAT[j]],
                            "value": None if pd.isna(r[FEAT[j]].iloc[0]) else round(float(r[FEAT[j]].iloc[0]), 4),
                            "shap_contribution_logodds": round(float(contrib[j]), 3)} for i, j in enumerate(top)]
    print(f"quant FY2010 panel AUC {np.mean(aucs):.3f} (n={len(te)}, fraud={int(te.misstate.sum())})")
    return {c: float(np.mean(v)) for c, v in res.items()}, shap, float(np.mean(aucs))


def narrative(aaer, d1, d2, rows):
    meta, X = [], []
    for y in range(1993, 2011):
        dd = d1 if y <= 2008 else d2
        meta += json.load(open(os.path.join(dd, f"meta_{y}.json")))
        X.append(sp.load_npz(os.path.join(dd, f"vec_{y}.npz")))
    X = sp.vstack(X).tocsr()
    fraud = {(int(r["CIK"]), int(r["YEARA"])) for r in csv.DictReader(open(aaer))}
    n = len(meta)
    fy = np.array([m["year"] for m in meta])
    cik = np.array([m["cik"] for m in meta])
    y = np.array([1 if (m["cik"], m["year"]) in fraud else 0 for m in meta])
    last, nov = {}, np.full(n, np.nan)
    for i in np.argsort(fy, kind="stable"):
        if cik[i] in last:
            nov[i] = 1 - float(X[i].multiply(X[last[cik[i]]]).sum())
        last[cik[i]] = i
    novf = np.where(np.isnan(nov), np.nanmedian(nov), nov)
    dense = np.column_stack([[m[k] for m in meta] for k in ("lm_negative", "lm_positive", "lm_uncertainty", "lm_litigious")]
                            + [np.log([m["n_words"] for m in meta]), novf, np.isnan(nov).astype(float)])
    tr, va, te = (fy >= TR[0]) & (fy <= TR[1]), (fy >= VA[0]) & (fy <= VA[1]), fy == TE
    svd = TruncatedSVD(100, random_state=0).fit(X[tr])
    Z = np.hstack([dense, svd.transform(X)])
    sc = StandardScaler().fit(Z[tr])
    Zs = sc.transform(Z)
    head = LogisticRegression(C=0.1, class_weight="balanced", max_iter=2000).fit(Zs[tr], y[tr])
    raw = head.decision_function(Zs)
    platt = LogisticRegression().fit(raw[va].reshape(-1, 1), y[va])
    p = platt.predict_proba(raw.reshape(-1, 1))[:, 1]
    auc = roc_auc_score(y[te], raw[te]) if y[te].sum() else float("nan")
    print(f"narrative FY2010 AUC {auc:.3f} (n={te.sum()}, fraud={y[te].sum()})")
    kept = json.load(open(os.path.join(d2, "kept_2010.json")))
    hv = HashingVectorizer(n_features=2 ** 18, alternate_sign=False, norm="l2", stop_words="english")
    w = head.coef_[0]
    idx = {(m["cik"], m["year"]): i for i, m in enumerate(meta)}
    out = {}
    for r in rows:
        i = idx.get((int(r["cik"]), TE))
        if i is None:
            continue
        t = kept.get(meta[i]["filename"], "")
        ss = [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if 15 <= len(s.split()) <= 80]
        top = []
        if ss:
            dd = np.tile(sc.mean_[:7], (len(ss), 1))
            s = sc.transform(np.hstack([dd, svd.transform(hv.transform(ss))]))[:, 7:] @ w[7:]
            top = [ss[k] for k in np.argsort(-s)[:5]]
        m = meta[i]
        out[r["case"]] = {"score": float(p[i]), "lm_negative": round(m["lm_negative"], 4), "lm_uncertainty": round(m["lm_uncertainty"], 4),
                          "lm_positive": round(m["lm_positive"], 4), "evidence": [{"id": f"N{k+1}", "sentence": s} for k, s in enumerate(top)]}
    return out, auc


def main(bao, aaer, d1, d2, rows_path):
    os.makedirs(os.path.join(OUT, "packets"), exist_ok=True)
    rows = json.load(open(rows_path))
    link = json.load(open("results/fraud_debate/fy2010_gvkey.json"))
    q, shap, qauc = quant(bao, link, rows)
    nar, nauc = narrative(aaer, d1, d2, rows)
    for r in rows:
        pk = {"case": r["case"], "fiscal_year": TE,
              "quant": ({"score": q[r["case"]], "base_rate_note": "calibrated probability; sample base rate about 0.5-0.7%",
                         "evidence": shap[r["case"]]} if r["case"] in q else None),
              "narrative": nar.get(r["case"])}
        json.dump(pk, open(os.path.join(OUT, "packets", r["case"] + ".json"), "w"), indent=1)
    json.dump({"quant_auc_fy2010_panel": qauc, "narrative_auc_fy2010_corpus": nauc}, open(os.path.join(OUT, "large_sample_auc.json"), "w"))
    print("quant scored", len(q), "narrative scored", len(nar))




def mask(rows_path):
    """Same masking as packets.mask_packets, with names from the FY2010 rows file."""
    from experiment.fraud_debate.edgar_mdna import LM_CSV
    vocab = {r.split(",")[0].lower() for r in open(LM_CSV).read().splitlines()[1:]}
    vocab |= {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december", "sg", "r", "d"}
    generic = {"inc", "corp", "co", "company", "group", "the", "of", "and", "services", "international", "holdings", "technologies", "trust", "llc", "lp"}
    for r in json.load(open(rows_path)):
        f = os.path.join(OUT, "packets", r["case"] + ".json")
        pk = json.load(open(f))
        if not pk.get("narrative"):
            continue
        names = {w.lower() for w in re.findall(r"[A-Za-z]+", r["name"])} - generic
        for e in pk["narrative"]["evidence"]:
            toks = re.split(r"(\W+)", e["sentence"])
            first = True
            for i, t in enumerate(toks):
                if not re.match(r"[A-Za-z]", t):
                    continue
                if t.lower() in names or (not first and t[0].isupper() and t.lower() not in vocab):
                    toks[i] = "[NAME]"
                first = False
            e["sentence"] = "".join(toks)
        json.dump(pk, open(f, "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:6])
    mask(sys.argv[5])
