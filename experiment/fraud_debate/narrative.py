"""FraudDebate-Agent replication, part 2: Narrative Auditor.

Paper: MD&A (Item 7) + prior-year MD&A -> LM tone/uncertainty, YoY novelty (1 - cosine of FinBERT embeddings),
FinBERT embedding -> small head trained on fraud labels (focal loss), calibrated; outputs score + most-attributed sentences.
Here (CPU): LM negative/positive/uncertainty/litigious shares, log length, novelty from hashed TF vectors,
100-d TruncatedSVD of hashed TF (stand-in for FinBERT embedding) -> class-weighted logistic head, Platt-calibrated.
Labels: EDGAR-CORPUS "year" is the fiscal year the 10-K covers (checked on sample MD&As); fraud if (CIK, year) is in Bao's AAER_firm_year.csv.
Split by fiscal year as in the paper: train 1993-99, calibrate 2000-02, test 2003-08.
Pair docs: the 10-K for fiscal year t (bao_pairs*.csv column t).

  python3 -m experiment.fraud_debate.narrative <mdna_dir> <AAER_firm_year.csv>
"""
import csv
import json
import os
import re
import sys

import numpy as np
import scipy.sparse as sp
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

PAIRS = ["results/audit_v5/bao_pairs.csv", "results/audit_v5/bao_pairs2.csv"]
OUT = "results/fraud_debate/narrative_pairs.csv"
SENT = "results/fraud_debate/narrative_sentences.json"


def load(mdir):
    meta, X = [], []
    for y in range(1993, 2010):
        m = json.load(open(os.path.join(mdir, f"meta_{y}.json")))
        meta += m
        X.append(sp.load_npz(os.path.join(mdir, f"vec_{y}.npz")))
    return meta, sp.vstack(X).tocsr()


def main(mdir, aaer):
    meta, X = load(mdir)
    fraud = {(int(r["CIK"]), int(r["YEARA"])) for r in csv.DictReader(open(aaer))}
    n = len(meta)
    fy = np.array([m["year"] for m in meta])
    cik = np.array([m["cik"] for m in meta])
    y = np.array([1 if (m["cik"], m["year"]) in fraud else 0 for m in meta])
    # novelty vs same CIK's previous filing
    last = {}
    nov = np.full(n, np.nan)
    order = np.argsort([m["year"] for m in meta], kind="stable")
    for i in order:
        c = cik[i]
        if c in last:
            nov[i] = 1 - float(X[i].multiply(X[last[c]]).sum())
        last[c] = i
    nov_fill = np.where(np.isnan(nov), np.nanmedian(nov), nov)
    dense = np.column_stack([[m[k] for m in meta] for k in ("lm_negative", "lm_positive", "lm_uncertainty", "lm_litigious")]
                            + [np.log([m["n_words"] for m in meta]), nov_fill, np.isnan(nov).astype(float)])
    tr, va, te = (fy >= 1993) & (fy <= 1999), (fy >= 2000) & (fy <= 2002), (fy >= 2003) & (fy <= 2008)
    svd = TruncatedSVD(100, random_state=0).fit(X[tr])
    Z = np.hstack([dense, svd.transform(X)])
    sc = StandardScaler().fit(Z[tr])
    Zs = sc.transform(Z)
    head = LogisticRegression(C=0.1, class_weight="balanced", max_iter=2000).fit(Zs[tr], y[tr])
    raw = head.decision_function(Zs)
    platt = LogisticRegression().fit(raw[va].reshape(-1, 1), y[va])
    p = platt.predict_proba(raw.reshape(-1, 1))[:, 1]
    print(f"docs {n}; train {tr.sum()} ({y[tr].sum()} fraud), val {va.sum()} ({y[va].sum()}), test {te.sum()} ({y[te].sum()})")
    print(f"narrative test AUC FY2003-08: {roc_auc_score(y[te], raw[te]):.3f}")
    # tone-only head (LM + novelty only), for reference
    h2 = LogisticRegression(class_weight="balanced", max_iter=2000).fit(Zs[tr][:, :7], y[tr])
    print(f"tone+novelty only test AUC: {roc_auc_score(y[te], h2.decision_function(Zs[te][:, :7])):.3f}")

    idx = {m["filename"]: i for i, m in enumerate(meta)}
    kept = {}
    for yy in range(1993, 2010):
        kept.update(json.load(open(os.path.join(mdir, f"kept_{yy}.json"))))
    hv = HashingVectorizer(n_features=2 ** 18, alternate_sign=False, norm="l2", stop_words="english")
    w = head.coef_[0]

    def doc(c, t):
        for ext in (".txt", ".htm", ".html"):
            f = f"{int(c)}_{t}{ext}"
            if f in idx:
                return f
        return None

    def top_sentences(f, k=5):
        t = kept.get(f, "")
        ss = [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if 15 <= len(s.split()) <= 80]
        if not ss:
            return []
        V = hv.transform(ss)
        d = np.zeros((len(ss), 7))
        d[:, :] = sc.mean_[:7]  # hold dense features at their mean; attribute via the text-embedding part only
        Zs_ = sc.transform(np.hstack([d, svd.transform(V)]))
        s = Zs_[:, 7:] @ w[7:]
        return [ss[i] for i in np.argsort(-s)[:k]]

    rows, sents = [], {}
    allp = [pr for path in PAIRS for pr in csv.DictReader(open(path))]
    for k, pr in enumerate(allp):
        if True:
            pair = "p%02d" % (k + 1)
            ff, fc = doc(pr["fraud_cik"], pr["t"]), doc(pr["control_cik"], pr["t"])
            r = {"pair": pair, "fraud": pr["fraud_name"], "control": pr["control_name"], "fraud_doc": ff, "control_doc": fc}
            if ff and fc:
                pf, pc = p[idx[ff]], p[idx[fc]]
                r.update(p_fraud=round(pf, 4), p_control=round(pc, 4), narr_ok=1.0 if pf > pc else (0.5 if pf == pc else 0.0))
                sents[pr["fraud_case"]] = top_sentences(ff)
                sents[pr["control_case"]] = top_sentences(fc)
            rows.append(r)
    with open(OUT, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=["pair", "fraud", "control", "fraud_doc", "control_doc", "p_fraud", "p_control", "narr_ok"])
        wr.writeheader()
        wr.writerows(rows)
    json.dump(sents, open(SENT, "w"), indent=1)
    ok = [r["narr_ok"] for r in rows if "narr_ok" in r]
    print(f"pairs with both MD&As: {len(ok)}; narrative right {sum(ok)}/{len(ok)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
