"""FraudDebate-Agent replication, part 3 input: per-firm evidence packets for the two LLM executors.

Executor A (quantitative anchor) gets the Quant agent's calibrated score and its top-6 SHAP features (value, contribution).
Executor B (narrative anchor) gets the Narrative agent's score, LM tone shares, novelty and the 5 most-attributed MD&A sentences.
No firm names; ids are case ids. Peer agent is not built (Bao panel has no SIC).

  python3 -m experiment.fraud_debate.packets <data_FraudDetection_JAR2020.csv> <outdir>
"""
import csv
import json
import os
import sys

import numpy as np
import pandas as pd
import xgboost as xgb

from experiment.fraud_debate.quant import FEAT, PAIRS, fit

DESC = {"act": "current assets", "ap": "accounts payable", "at": "total assets", "ceq": "common equity", "che": "cash and short-term investments",
        "cogs": "cost of goods sold", "csho": "shares outstanding", "dlc": "debt in current liabilities", "dltis": "long-term debt issued",
        "dltt": "long-term debt", "dp": "depreciation and amortization", "ib": "income before extraordinary items", "invt": "inventory",
        "ivao": "other investments and advances", "ivst": "short-term investments", "lct": "current liabilities", "lt": "total liabilities",
        "ni": "net income", "ppegt": "gross PP&E", "pstk": "preferred stock", "re": "retained earnings", "rect": "receivables", "sale": "sales",
        "sstk": "sale of common/preferred stock", "txp": "income taxes payable", "txt": "income tax expense", "xint": "interest expense",
        "prcc_f": "fiscal year-end share price", "dch_wc": "change in working-capital accruals (WC accruals)", "ch_rsst": "RSST accruals",
        "dch_rec": "change in receivables / assets", "dch_inv": "change in inventory / assets", "soft_assets": "soft assets share",
        "ch_cs": "change in cash sales", "ch_cm": "change in cash margin", "ch_roa": "change in ROA", "issue": "securities issued (0/1)",
        "bm": "book-to-market", "dpi": "depreciation index", "reoa": "retained earnings / assets", "EBIT": "EBIT / assets", "ch_fcf": "change in free cash flow"}


def main(path, outdir):
    os.makedirs(outdir, exist_ok=True)
    d = pd.read_csv(path)
    d["gvkey"] = d.gvkey.astype(str)
    d[FEAT] = d[FEAT].replace([np.inf, -np.inf], np.nan)
    tr = d[(d.fyear >= 1993) & (d.fyear <= 1999)]
    va = d[(d.fyear >= 2000) & (d.fyear <= 2002)]
    cal = fit(tr, va, 0)
    booster = cal.calibrated_classifiers_[0].estimator
    booster = getattr(booster, "estimator", booster).get_booster()
    narr = {r["pair"]: r for r in csv.DictReader(open("results/fraud_debate/narrative_pairs.csv"))}
    sents = json.load(open("results/fraud_debate/narrative_sentences.json"))
    mdna_meta = {}
    for y in range(2003, 2010):
        for m in json.load(open(f"/tmp/fd/mdna/meta_{y}.json")):
            mdna_meta[m["filename"]] = m
    qp = {(r["pair"], r["variant"]): r for r in csv.DictReader(open("results/fraud_debate/quant_pairs.csv"))}
    for p in csv.DictReader(open(PAIRS)):
        for role in ("fraud", "control"):
            case = p[role + "_case"]
            row = d[(d.gvkey == p[role + "_gvkey"]) & (d.fyear == int(p["t"]))]
            contrib = booster.predict(xgb.DMatrix(row[FEAT]), pred_contribs=True)[0][:-1]
            top = np.argsort(-np.abs(contrib))[:6]
            q = qp[(p["pair"], "paper_split")]
            pk = {"case": case, "fiscal_year": int(p["t"]),
                  "quant": {"score": float(q["p_" + role]), "base_rate_note": "calibrated probability; sample base rate about 0.7%",
                            "evidence": [{"id": f"Q{i+1}", "feature": FEAT[j], "meaning": DESC[FEAT[j]],
                                          "value": None if pd.isna(row[FEAT[j]].iloc[0]) else round(float(row[FEAT[j]].iloc[0]), 4),
                                          "shap_contribution_logodds": round(float(contrib[j]), 3)} for i, j in enumerate(top)]}}
            n = narr.get(p["pair"])
            docf = n and n.get(role + "_doc")
            if docf and n.get("p_" + role):
                m = mdna_meta.get(docf, {})
                pk["narrative"] = {"score": float(n["p_" + role]), "lm_negative": round(m.get("lm_negative", 0), 4),
                                   "lm_uncertainty": round(m.get("lm_uncertainty", 0), 4), "lm_positive": round(m.get("lm_positive", 0), 4),
                                   "evidence": [{"id": f"N{i+1}", "sentence": s} for i, s in enumerate(sents.get(case, []))]}
            else:
                pk["narrative"] = None
            json.dump(pk, open(os.path.join(outdir, f"{case}.json"), "w"), indent=1)
            print(case, pk["quant"]["score"], bool(pk["narrative"]))




def mask_packets(outdir):
    """Mask names in narrative sentences: firm-name words of both pair firms, and any capitalized word (not sentence-initial)
    that is not in the Loughran-McDonald word list (a ~86k-word English dictionary) -> [NAME]."""
    import re
    from experiment.fraud_debate.edgar_mdna import LM_CSV
    vocab = {r.split(",")[0].lower() for r in open(LM_CSV).read().splitlines()[1:]}
    vocab |= {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december", "sg", "r", "d"}
    generic = {"inc", "corp", "co", "company", "group", "the", "of", "and", "services", "international", "holdings", "technologies", "trust"}
    names = {}
    for path in ("results/audit_v5/bao_pairs.csv", "results/audit_v5/bao_pairs2.csv"):
        for r in csv.DictReader(open(path)):
            ws = {w.lower() for n in (r["fraud_name"], r["control_name"]) for w in re.findall(r"[A-Za-z]+", n)} - generic
            names[r["fraud_case"]] = names[r["control_case"]] = ws
    for f in os.listdir(outdir):
        pk = json.load(open(os.path.join(outdir, f)))
        if not pk.get("narrative"):
            continue
        for e in pk["narrative"]["evidence"]:
            toks = re.split(r"(\W+)", e["sentence"])
            first = True
            for i, t in enumerate(toks):
                if not re.match(r"[A-Za-z]", t):
                    continue
                if t.lower() in names[pk["case"]] or (not first and t[0].isupper() and t.lower() not in vocab):
                    toks[i] = "[NAME]"
                first = False
            e["sentence"] = "".join(toks)
        json.dump(pk, open(os.path.join(outdir, f), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    mask_packets(sys.argv[2])
