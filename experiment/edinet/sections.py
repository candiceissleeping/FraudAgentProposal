"""Extraction component: which parts of the report carry signal, and a fixed short list for the LLM.

What the dataset's `text` column is
  A JSON object of named sections taken from the XBRL text blocks of the annual report (50 distinct section
  names in train). It is NOT the full report: notes to the financial statements, the auditor's report, the
  post-2018 MD&A block and the internal-control report are absent. profile() documents this.

probe()
  For each section, a bag-of-characters classifier (TF-IDF of 1-3 character n-grams + logistic regression)
  is cross-validated on TRAIN with companies kept together. Digits are replaced by "0" so that the model
  cannot simply read the year. Reported: AUC, and AUC within the same fiscal year (pairs of a fraud and a
  non-fraud document from the same year only), because fraud documents are older on average and section
  names changed with the 2018-2019 disclosure reform.
  A bag-of-characters model is a crude stand-in for an LLM reading the section; the probe shows where
  surface signal exists, not how well an LLM would use it.

extracted_prompt()
  Pilot condition e1: tables + KEEP sections only. KEEP was fixed from the section list and their meaning
  BEFORE looking at probe results or any LLM output (see reports/edinet-agent-research-design.md).

Usage
  python -m experiment.edinet.sections profile
  python -m experiment.edinet.sections probe
"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline

from . import data, stats

OUT = "results/edinet/sections"

# Narrative sections where management describes the business, its risks, governance and accounting choices.
# Dropped: share-count / shareholder / treasury-stock / stock-price boilerplate, equipment lists, R&D, and the
# text copies of the financial statements (the same numbers are already in the tables).
KEEP = [
    "沿革", "事業の内容", "関係会社の状況", "従業員の状況",
    "経営方針、経営環境及び対処すべき課題等", "事業等のリスク",
    "業績等の概要", "財政状態、経営成績及びキャッシュ・フローの状況の分析", "生産、受注及び販売の状況",
    "経営上の重要な契約等",
    "コーポレート・ガバナンスの状況 [テキストブロック", "役員の状況",
    "監査証明について、経理の状況", "監査公認会計士等に対する報酬の内容", "監査報酬の決定方針",
    "連結財務諸表作成のための基本となる重要な事項",
    "連結子会社の数及び主要な連結子会社の名称", "主要な非連結子会社の名称及び連結の範囲から除いた理由",
]


# Second list (pilot condition e2), chosen AFTER the probe: every section whose bag-of-characters probe reached a
# within-year AUC of 0.60 or more on TRAIN (results/edinet/sections/section_probe.csv). The pilot's 100
# documents are part of TRAIN, so this choice has seen them (through cross-validated scores only); e2 results on
# the pilot subset are therefore slightly optimistic and are reported as such.
KEEP_PROBE = [
    "配当政策", "経営方針、経営環境及び対処すべき課題等",
    "連結貸借対照表", "連結損益計算書", "連結包括利益計算書", "連結株主資本等変動計算書", "連結キャッシュ・フロー計算書",
    "最近5年間の事業年度別最高・最低株価",
]


def extracted_text(row, keep=KEEP):
    t = data.text_sections(row)
    return json.dumps({k: t[k] for k in t if k in keep}, ensure_ascii=False)


def extracted_prompt(row, keep=KEEP):
    from .pilot import PROMPT_ORIG
    parts = [f"{s}: {row[s]}" for s in data.SHEETS[:4]] + [f"text: {extracted_text(row, keep)}"]
    return PROMPT_ORIG + "\n".join(parts)


def profile():
    df = data.load()
    rows = {}
    for _, r in df.iterrows():
        for k, v in data.text_sections(r).items():
            d = rows.setdefault(k, {"n": 0, "chars": 0, "n_fraud": 0, "n_nonfraud": 0, "fy": []})
            d["n"] += 1
            d["chars"] += len(str(v))
            d["n_fraud" if r.label else "n_nonfraud"] += 1
            d["fy"].append(r.fy)
    n1, n0 = int(df.label.sum()), int((1 - df.label).sum())
    tab = pd.DataFrame([{"section": k, "share_of_docs": d["n"] / len(df), "share_fraud": d["n_fraud"] / n1,
                         "share_nonfraud": d["n_nonfraud"] / n0, "mean_chars": d["chars"] / d["n"],
                         "first_fy": min(d["fy"]), "last_fy": max(d["fy"]), "kept_in_e1": k in KEEP}
                        for k, d in rows.items()]).sort_values("share_of_docs", ascending=False)
    os.makedirs(OUT, exist_ok=True)
    tab.to_csv(f"{OUT}/section_profile.csv", index=False)
    full = df.text.str.len()
    kept = df.apply(lambda r: len(extracted_text(r)), axis=1)
    print(f"mean chars of text column: all sections {full.mean():.0f}, KEEP only {kept.mean():.0f} "
          f"({kept.mean() / full.mean():.0%})")
    return tab


def _clf():
    return make_pipeline(TfidfVectorizer(analyzer="char", ngram_range=(1, 3), min_df=3, max_features=60000,
                                         sublinear_tf=True),
                         LogisticRegression(C=3.0, max_iter=2000))


def _oof(texts, y, groups, seed=0):
    s = np.zeros(len(y))
    texts = np.asarray(texts, dtype=object)
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(texts, y, groups):
        m = _clf()
        m.fit(texts[tr], y[tr])
        s[te] = m.predict_proba(texts[te])[:, 1]
    return s


def _norm(t):
    return re.sub(r"[0-9０-９]", "0", str(t))


def probe(min_docs=250):
    df = data.load()
    secs = [data.text_sections(r) for _, r in df.iterrows()]
    y, groups, fy = df.label.values, df.edinet_code.values, df.fy.values
    names = pd.Series([k for s in secs for k in s]).value_counts()
    rows = []

    def add(name, texts, mask):
        s = _oof([_norm(t) for t in texts], y[mask], groups[mask])
        rows.append({"input": name, "n_docs": int(mask.sum()), "mean_chars": float(np.mean([len(t) for t in texts])),
                     "auc": stats.auc(y[mask], s), "auc_within_year": stats.stratified_auc(y[mask], s, fy[mask])})
        return s

    all_mask = np.ones(len(df), bool)
    s_all = add("ALL sections", [" ".join(str(v) for v in s.values()) for s in secs], all_mask)
    s_keep = add("KEEP sections (e1)", [" ".join(str(v) for k, v in s.items() if k in KEEP) for s in secs], all_mask)
    add("DROPPED sections", [" ".join(str(v) for k, v in s.items() if k not in KEEP) for s in secs], all_mask)
    add("section NAMES only (which blocks exist)", [" | ".join(sorted(s)) for s in secs], all_mask)
    for k in names.index:
        if names[k] < min_docs:
            continue
        mask = np.array([k in s for s in secs])
        if len(set(y[mask])) < 2:
            continue
        add(k, [str(s[k]) for s, m in zip(secs, mask) if m], mask)
    tab = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    tab.to_csv(f"{OUT}/section_probe.csv", index=False)
    pd.DataFrame({"doc_id": df.doc_id, "text_all_oof": s_all, "text_keep_oof": s_keep}).to_csv(
        f"{OUT}/text_oof.csv", index=False)
    return tab


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    cmd = sys.argv[1] if len(sys.argv) > 1 else "profile"
    print((profile() if cmd == "profile" else probe()).round(3).to_string(index=False))
