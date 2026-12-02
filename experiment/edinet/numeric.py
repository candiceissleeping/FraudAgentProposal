"""Numeric component: compute financial indicators in code instead of letting the LLM eyeball the tables.

Three uses
  1. features()        ratios, year-over-year changes, accruals, Beneish M-score components, parts of Dechow F
  2. cv_report()       classical models on the TRAIN split with company-grouped cross-validation, plus
                       "shortcut" probes (fiscal year only, size only) that show how much a score can gain
                       without looking at any accounting signal
  3. briefing_prompts  a short computed-indicator block appended to the LLM input (pilot condition n1)

Mapping to the published formulas (Beneish 1999; Dechow, Ge, Larson & Sloan 2011)
  The dataset's tables hold CurrentYear and Prior1Year for a fixed vocabulary of Japanese account names.
  All eight Beneish components need only those two years and can be computed when the accounts are present.
  Dechow F-score model 1 needs changes in balance-sheet items between t-1 and t (available) but RSST accruals
  and "change in ROA" also need t-2 balances, which the BS column usually lacks; those two terms are
  approximated (see comments) and the published coefficients are therefore NOT applied. The components are
  used as features only.

Usage
  python -m experiment.edinet.numeric coverage     # which accounts / indicators can be computed
  python -m experiment.edinet.numeric cv           # grouped CV on train, writes results/edinet/numeric/
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import data, stats

OUT = "results/edinet/numeric"
C, P = "CurrentYear", "Prior1Year"


def _first(tab, names, year):
    for n in names:
        v = tab.get(n, {}).get(year)
        if v is not None:
            return v
    return np.nan


def _sum(tab, names, year):
    vals = [tab.get(n, {}).get(year) for n in names]
    vals = [v for v in vals if v is not None]
    return float(sum(vals)) if vals else np.nan


def _div(a, b):
    return a / b if (b is not None and not np.isnan(b) and b != 0 and not np.isnan(a)) else np.nan


def raw_items(row):
    """Pick the accounts needed for the formulas, for current and prior year."""
    sm, bs, pl, cf = (data.table(row, s) for s in ("summary", "bs", "pl", "cf"))
    it = {}
    for y, t in ((C, "t"), (P, "p")):
        it[f"sales_{t}"] = _first(pl, ["売上高"], y) if not np.isnan(_first(pl, ["売上高"], y)) else _first(sm, ["売上高"], y)
        it[f"cogs_{t}"] = _first(pl, ["売上原価"], y)
        it[f"gp_{t}"] = _first(pl, ["売上総利益又は売上総損失（△)"], y)
        it[f"sga_{t}"] = _first(pl, ["販売費及び一般管理費"], y)
        it[f"op_{t}"] = _first(pl, ["営業利益"], y)
        it[f"ord_{t}"] = _first(pl, ["経常利益"], y)
        ni = _first(pl, ["親会社株主に帰属する当期純利益", "当期利益"], y)
        it[f"ni_{t}"] = ni if not np.isnan(ni) else _first(
            sm, ["親会社株主に帰属する当期純利益", "当期純利益又は当期純損失", "親会社株主に帰属する当期純利益 (IFRS)"], y)
        it[f"extra_gain_{t}"] = _first(pl, ["特別利益合計"], y)
        it[f"extra_loss_{t}"] = _first(pl, ["特別損失合計"], y)
        rec = _sum(bs, ["受取手形及び売掛金", "売掛金", "電子記録債権"], y)
        it[f"rec_{t}"] = rec
        inv = _first(bs, ["棚卸資産"], y)
        it[f"inv_{t}"] = inv if not np.isnan(inv) else _sum(bs, ["商品及び製品", "商品", "仕掛品", "原材料及び貯蔵品", "原材料"], y)
        it[f"ca_{t}"] = _first(bs, ["流動資産"], y)
        it[f"ppe_{t}"] = _first(bs, ["有形固定資産"], y)
        it[f"ta_{t}"] = _first(bs, ["総資産"], y) if not np.isnan(_first(bs, ["総資産"], y)) else _first(sm, ["総資産額"], y)
        it[f"cl_{t}"] = _first(bs, ["流動負債"], y)
        it[f"ltd_{t}"] = _sum(bs, ["長期借入金", "社債"], y)
        it[f"std_{t}"] = _sum(bs, ["短期借入金", "１年内返済予定の長期借入金", "１年内償還予定の社債"], y)
        it[f"tl_{t}"] = _first(bs, ["負債"], y)
        it[f"eq_{t}"] = _first(bs, ["純資産"], y)
        it[f"cash_{t}"] = _first(bs, ["現金及び預金", "現金及び現金同等物"], y)
        it[f"invsec_{t}"] = _first(bs, ["投資有価証券"], y)
        it[f"allow_{t}"] = _first(bs, ["貸倒引当金"], y)
        it[f"dep_{t}"] = _first(cf, ["減価償却費及び償却費"], y)
        it[f"cfo_{t}"] = _first(cf, ["営業キャッシュフロー"], y) if not np.isnan(_first(cf, ["営業キャッシュフロー"], y)) else _first(sm, ["営業活動によるキャッシュ・フロー"], y)
        it[f"cfi_{t}"] = _first(cf, ["投資キャッシュフロー"], y)
        it[f"cff_{t}"] = _first(cf, ["財務キャッシュフロー"], y)
        it[f"pretax_{t}"] = _first(cf, ["税引前当期純利益"], y)
        it[f"issue_{t}"] = _sum(cf, ["社債の発行による収入", "長期借入れによる収入"], y)
        it[f"emp_{t}"] = _first(sm, ["従業員数"], y)
    # five-year history from the summary
    for k, name in (("sales", "売上高"), ("ord", "経常利益"), ("ta", "総資産額"), ("cfo", "営業活動によるキャッシュ・フロー"),
                    ("eqr", "自己資本比率"), ("roe", "自己資本利益率、経営指標等")):
        for y in ("Prior4Year", "Prior3Year", "Prior2Year", "Prior1Year", "CurrentYear"):
            it[f"h_{k}_{y}"] = _first(sm, [name], y)
    return it


def features(row):
    it = raw_items(row)
    g = it.get
    f = {}
    # --- size (kept separate: the paper notes its logistic model leans on size) ---
    f["log_ta"] = np.log(g("ta_t")) if g("ta_t") and g("ta_t") > 0 else np.nan
    f["log_sales"] = np.log(g("sales_t")) if g("sales_t") and g("sales_t") > 0 else np.nan
    # --- Beneish (1999) components ---
    f["DSRI"] = _div(_div(g("rec_t"), g("sales_t")), _div(g("rec_p"), g("sales_p")))
    gm_t, gm_p = _div(g("gp_t"), g("sales_t")), _div(g("gp_p"), g("sales_p"))
    f["GMI"] = _div(gm_p, gm_t)
    aq = lambda t: 1 - _div(g(f"ca_{t}") + g(f"ppe_{t}"), g(f"ta_{t}"))
    f["AQI"] = _div(aq("t"), aq("p"))
    f["SGI"] = _div(g("sales_t"), g("sales_p"))
    dr = lambda t: _div(g(f"dep_{t}"), g(f"dep_{t}") + g(f"ppe_{t}"))
    f["DEPI"] = _div(dr("p"), dr("t"))
    f["SGAI"] = _div(_div(g("sga_t"), g("sales_t")), _div(g("sga_p"), g("sales_p")))
    lev = lambda t: _div((0 if np.isnan(g(f"ltd_{t}")) else g(f"ltd_{t}")) + g(f"cl_{t}"), g(f"ta_{t}"))  # no long-term debt line = 0
    f["LVGI"] = _div(lev("t"), lev("p"))
    f["TATA"] = _div(g("ni_t") - g("cfo_t"), g("ta_t"))
    comps = [f[k] for k in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "TATA", "LVGI")]
    f["beneish_m"] = (-4.84 + 0.92 * f["DSRI"] + 0.528 * f["GMI"] + 0.404 * f["AQI"] + 0.892 * f["SGI"]
                      + 0.115 * f["DEPI"] - 0.172 * f["SGAI"] + 4.679 * f["TATA"] - 0.327 * f["LVGI"]
                      ) if not any(np.isnan(c) for c in comps) else np.nan
    # --- Dechow et al. (2011) F-score model-1 ingredients (approximations noted) ---
    avg_ta = (g("ta_t") + g("ta_p")) / 2
    f["F_ch_rec"] = _div(g("rec_t") - g("rec_p"), avg_ta)
    f["F_ch_inv"] = _div(g("inv_t") - g("inv_p"), avg_ta)
    f["F_soft_assets"] = _div(g("ta_t") - g("ppe_t") - g("cash_t"), g("ta_t"))
    f["F_ch_cash_sales"] = _div((g("sales_t") - (g("rec_t") - g("rec_p"))), g("sales_p") ) - 1  # approx: prior-year cash sales ~ prior sales
    f["F_ch_roa"] = _div(g("ni_t"), avg_ta) - _div(g("ni_p"), g("ta_p"))  # approx: prior ROA on year-end assets
    f["F_issuance"] = float(g("issue_t") > 0) if not np.isnan(g("issue_t")) else 0.0  # debt only; equity issues not in the tables
    # RSST accruals approx: change in non-cash net operating assets, scaled
    noa = lambda t: (g(f"ta_{t}") - g(f"cash_{t}")) - (g(f"tl_{t}") - (0 if np.isnan(g(f"ltd_{t}")) else g(f"ltd_{t}")) - (0 if np.isnan(g(f"std_{t}")) else g(f"std_{t}")))
    f["F_rsst_acc"] = _div(noa("t") - noa("p"), avg_ta)
    # --- plain ratios and changes ---
    f["gross_margin"] = gm_t
    f["op_margin"] = _div(g("op_t"), g("sales_t"))
    f["ch_op_margin"] = f["op_margin"] - _div(g("op_p"), g("sales_p"))
    f["net_margin"] = _div(g("ni_t"), g("sales_t"))
    f["roa"] = _div(g("ni_t"), g("ta_t"))
    f["cfo_to_ni"] = _div(g("cfo_t"), g("ni_t"))
    f["cfo_to_ta"] = _div(g("cfo_t"), g("ta_t"))
    f["cfo_neg"] = float(g("cfo_t") < 0) if not np.isnan(g("cfo_t")) else np.nan
    f["ni_neg"] = float(g("ni_t") < 0) if not np.isnan(g("ni_t")) else np.nan
    f["ni_pos_cfo_neg"] = float((g("ni_t") > 0) and (g("cfo_t") < 0)) if not (np.isnan(g("ni_t")) or np.isnan(g("cfo_t"))) else np.nan
    f["rec_days"] = 365 * _div(g("rec_t"), g("sales_t"))
    f["inv_days"] = 365 * _div(g("inv_t"), g("cogs_t"))
    f["ch_rec_days"] = f["rec_days"] - 365 * _div(g("rec_p"), g("sales_p"))
    f["ch_inv_days"] = f["inv_days"] - 365 * _div(g("inv_p"), g("cogs_p"))
    f["current_ratio"] = _div(g("ca_t"), g("cl_t"))
    f["equity_ratio"] = _div(g("eq_t"), g("ta_t"))
    f["debt_to_ta"] = _div((0 if np.isnan(g("ltd_t")) else g("ltd_t")) + (0 if np.isnan(g("std_t")) else g("std_t")), g("ta_t"))
    f["ta_growth"] = _div(g("ta_t"), g("ta_p")) - 1
    f["emp_growth"] = _div(g("emp_t"), g("emp_p")) - 1
    f["sales_per_emp_growth"] = _div(_div(g("sales_t"), g("emp_t")), _div(g("sales_p"), g("emp_p"))) - 1
    f["extra_gain_to_pretax"] = _div(g("extra_gain_t"), abs(g("pretax_t")) if not np.isnan(g("pretax_t")) else np.nan)
    f["extra_loss_to_sales"] = _div(g("extra_loss_t"), g("sales_t"))
    f["allow_to_rec"] = _div(abs(g("allow_t")) if not np.isnan(g("allow_t")) else np.nan, g("rec_t"))
    f["invsec_to_ta"] = _div(g("invsec_t"), g("ta_t"))
    # --- five-year pattern from the summary ---
    hs = [it[f"h_sales_{y}"] for y in ("Prior4Year", "Prior3Year", "Prior2Year", "Prior1Year", "CurrentYear")]
    ho = [it[f"h_ord_{y}"] for y in ("Prior4Year", "Prior3Year", "Prior2Year", "Prior1Year", "CurrentYear")]
    hc = [it[f"h_cfo_{y}"] for y in ("Prior4Year", "Prior3Year", "Prior2Year", "Prior1Year", "CurrentYear")]
    gr = [_div(b, a) - 1 for a, b in zip(hs[:-1], hs[1:])]
    grv = [x for x in gr if not np.isnan(x)]
    f["sales_cagr4"] = (_div(hs[-1], hs[0]) ** 0.25 - 1) if (not np.isnan(_div(hs[-1], hs[0])) and _div(hs[-1], hs[0]) > 0) else np.nan
    f["sales_growth_sd"] = float(np.std(grv)) if len(grv) >= 3 else np.nan
    f["n_loss_years5"] = float(sum(1 for x in ho if not np.isnan(x) and x < 0))
    f["n_neg_cfo_years5"] = float(sum(1 for x in hc if not np.isnan(x) and x < 0))
    f["cum_cfo_minus_ord5"] = _div(np.nansum(hc) - np.nansum(ho), g("ta_t")) if not np.all(np.isnan(hc)) else np.nan
    for k, v in f.items():  # ratios explode when a denominator is tiny; cap so models are not driven by them
        if isinstance(v, float) and not np.isnan(v) and np.isinf(v):
            f[k] = np.nan
    return f


BENEISH = ["DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"]
DECHOW = ["F_rsst_acc", "F_ch_rec", "F_ch_inv", "F_soft_assets", "F_ch_cash_sales", "F_ch_roa", "F_issuance"]
SIZE = ["log_ta", "log_sales"]


def feature_frame(df):
    X = pd.DataFrame([features(r) for _, r in df.iterrows()], index=df.index)
    return X.clip(lower=X.quantile(0.01), upper=X.quantile(0.99), axis=1)  # winsorise at 1% / 99%


def summary_frame(df):
    """The paper's own classical-model input (logistic.py): every Summary value as one column."""
    rows = []
    for _, r in df.iterrows():
        d = {}
        for k, v in data.table(r, "summary").items():
            for y, x in v.items():
                d[f"{k}_{y}"] = x
        rows.append(d)
    return pd.DataFrame(rows, index=df.index)


def oof(model, X, y, groups, seed=0, n_splits=5):
    """Out-of-fold scores: each document is scored by a model that never saw its company."""
    s = np.zeros(len(y))
    for tr, te in StratifiedGroupKFold(n_splits, shuffle=True, random_state=seed).split(X, y, groups):
        m = model()
        m.fit(X.iloc[tr], y[tr])
        s[te] = m.predict_proba(X.iloc[te])[:, 1]
    return s


def lr():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000))


def rf():
    return make_pipeline(SimpleImputer(strategy="median"),
                         RandomForestClassifier(n_estimators=500, min_samples_leaf=3, random_state=0, n_jobs=4))


def gb():
    return HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=0)


def cv_report(seeds=(0, 1, 2)):
    df = data.load()
    y, groups, fy = df.label.values, df.edinet_code.values, df.fy.values
    F, S = feature_frame(df), summary_frame(df)
    year = pd.DataFrame({"fy": fy}, index=df.index)
    sets = {
        "calendar only (fiscal year)": (year, lr),
        "size only (log assets, log sales)": (F[SIZE], lr),
        "calendar + size": (pd.concat([year, F[SIZE]], axis=1), lr),
        "paper's Summary columns, logistic": (S, lr),
        "paper's Summary columns, random forest": (S, rf),
        "Beneish 8 components, logistic": (F[BENEISH], lr),
        "Dechow F ingredients, logistic": (F[DECHOW], lr),
        "all engineered indicators (no size), logistic": (F.drop(columns=SIZE + ["beneish_m"]), lr),
        "all engineered indicators (no size), random forest": (F.drop(columns=SIZE + ["beneish_m"]), rf),
        "all engineered indicators (no size), boosting": (F.drop(columns=SIZE + ["beneish_m"]), gb),
        "all engineered indicators + size, random forest": (F.drop(columns=["beneish_m"]), rf),
    }
    rows, keep = [], {}
    for name, (X, mk) in sets.items():
        aucs, wy = [], []
        for sd in seeds:
            s = oof(mk, X, y, groups, seed=sd)
            aucs.append(stats.auc(y, s))
            wy.append(stats.stratified_auc(y, s, fy))
            if sd == seeds[0]:
                keep[name] = s
        ci = stats.cluster_boot(y, keep[name], groups=groups, B=1000, seed=1)
        rows.append({"model": name, "n_features": X.shape[1], "auc_oof": np.mean(aucs), "sd_over_seeds": np.std(aucs),
                     "ci_lo": ci["lo"], "ci_hi": ci["hi"], "auc_within_year": np.mean(wy)})
    # Beneish M-score as published (no fitting at all)
    m = F["beneish_m"]
    ok = m.notna().values
    rows.append({"model": "Beneish M-score, published weights (no fitting)", "n_features": 8,
                 "auc_oof": stats.auc(y[ok], m[ok]), "sd_over_seeds": 0.0, "ci_lo": np.nan, "ci_hi": np.nan,
                 "auc_within_year": stats.stratified_auc(y[ok], m[ok].values, fy[ok])})
    os.makedirs(OUT, exist_ok=True)
    tab = pd.DataFrame(rows)
    tab.to_csv(f"{OUT}/cv_train.csv", index=False)
    pd.DataFrame({"doc_id": df.doc_id, "edinet_code": groups, "label": y, "fy": fy,
                  "numeric_rf_oof": keep["all engineered indicators (no size), random forest"],
                  "numeric_rf_size_oof": keep["all engineered indicators + size, random forest"],
                  "summary_rf_oof": keep["paper's Summary columns, random forest"],
                  "calendar_size_oof": keep["calendar + size"]}).to_csv(f"{OUT}/oof_scores.csv", index=False)
    cov = pd.DataFrame({"computable_share": F.notna().mean().round(3),
                        "auc_single": [stats.auc(y[F[c].notna().values], F[c].dropna().values) for c in F.columns]})
    cov.to_csv(f"{OUT}/indicator_coverage.csv")
    return tab, cov


# ------------------------------------------------------------------ LLM briefing (pilot condition n1)
NUMERIC_SENTENCE = (
    "The tables below are the figures as originally filed. Do not assume they are free of misstatement. "
    "A block titled COMPUTED INDICATORS follows the report: the ratios, year-over-year changes and accrual "
    "measures in it were calculated by a program from the tables, together with each value's percentile among "
    "other listed Japanese companies in a reference sample. Use those computed values rather than doing "
    "arithmetic yourself, and weigh them together with the narrative when judging whether the numbers and the "
    "story are consistent.\n")

LABELS = {
    "SGI": "Sales growth index (sales / prior sales)", "DSRI": "Days-sales-in-receivables index (Beneish DSRI)",
    "GMI": "Gross-margin index (prior margin / current; >1 = margin fell)", "AQI": "Asset-quality index (Beneish AQI)",
    "DEPI": "Depreciation index (Beneish DEPI)", "SGAI": "SG&A-to-sales index (Beneish SGAI)",
    "LVGI": "Leverage index (Beneish LVGI)", "TATA": "Total accruals / total assets ((net income - operating CF)/assets)",
    "F_ch_rec": "Change in receivables / average assets", "F_ch_inv": "Change in inventories / average assets",
    "F_soft_assets": "Soft assets share ((assets - PPE - cash)/assets)", "F_rsst_acc": "Change in net operating assets / average assets",
    "gross_margin": "Gross margin", "op_margin": "Operating margin", "ch_op_margin": "Change in operating margin (points)",
    "roa": "Return on assets", "cfo_to_ni": "Operating cash flow / net income", "cfo_to_ta": "Operating cash flow / assets",
    "rec_days": "Receivable days", "ch_rec_days": "Change in receivable days", "inv_days": "Inventory days",
    "ch_inv_days": "Change in inventory days", "current_ratio": "Current ratio", "equity_ratio": "Equity ratio",
    "debt_to_ta": "Interest-bearing debt / assets", "ta_growth": "Asset growth", "emp_growth": "Employee growth",
    "sales_per_emp_growth": "Growth in sales per employee", "extra_gain_to_pretax": "Extraordinary gains / |pre-tax income|",
    "extra_loss_to_sales": "Extraordinary losses / sales", "allow_to_rec": "Doubtful-account allowance / receivables",
    "sales_cagr4": "4-year sales CAGR", "sales_growth_sd": "Volatility of annual sales growth (5y)",
    "n_loss_years5": "Years with ordinary loss (of last 5)", "n_neg_cfo_years5": "Years with negative operating CF (of last 5)",
    "cum_cfo_minus_ord5": "5-year (operating CF - ordinary profit) / assets",
}


def briefing(fvals, ref):
    """Text block of computed indicators with percentiles against the reference frame `ref` (other companies)."""
    lines = ["COMPUTED INDICATORS (calculated by a program from the tables above; 'pct' = percentile among "
             f"{len(ref)} reference filings of other listed Japanese companies; n/a = accounts missing)"]
    for k, lab in LABELS.items():
        v = fvals.get(k)
        if v is None or np.isnan(v):
            lines.append(f"- {lab}: n/a")
            continue
        col = ref[k].dropna().values
        pct = 100 * (col < v).mean() if len(col) else float("nan")
        lines.append(f"- {lab}: {v:.3f} (pct {pct:.0f})")
    return "\n".join(lines)


def briefing_prompts(rows):
    """Prompts for pilot condition n1. Percentiles use every TRAIN filing of other companies. No label and no
    fitted model enters the briefing, so nothing about the answer leaks through it."""
    from .pilot import CPA_SENTENCE, PROMPT_ORIG, build_prompt
    df = data.load()
    Fraw = pd.DataFrame([features(r) for _, r in df.iterrows()], index=df.index)
    prompt = PROMPT_ORIG.replace(CPA_SENTENCE, NUMERIC_SENTENCE)
    items = []
    for _, r in rows.iterrows():
        ref = Fraw[(df.edinet_code != r.edinet_code).values]
        fv = features(r)
        items.append((r.doc_id, build_prompt(r, data.SHEETS, prompt) + "\n\n" + briefing(fv, ref)))
    return items


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "cv"
    pd.set_option("display.width", 200)
    tab, cov = cv_report()
    if cmd == "coverage":
        print(cov.round(3).to_string())
    else:
        print(tab.round(3).to_string(index=False))
