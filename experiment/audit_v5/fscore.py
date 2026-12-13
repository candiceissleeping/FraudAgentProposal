"""Round 9 (pilot_design.md section 17): Dechow et al. (2011) F-score, model 1, from figures an agent copied with
quotes. No model calls; the program checks every quote against the store before using the figure.

  python3 -m experiment.audit_v5.fscore <run> <case> [<case> ...]   # writes runs/<run>/fscore.json

Model 1 (Dechow, Ge, Larson & Sloan 2011, Contemporary Accounting Research 28(1)):
  pv = -7.893 + 0.790 rsst_acc + 2.518 ch_rec + 1.191 ch_inv + 1.979 soft_assets + 0.171 ch_cs - 0.932 ch_roa
       + 1.029 issue
  F = (e^pv / (1 + e^pv)) / 0.0037     (0.0037 = unconditional misstatement rate in their sample)
Only the order of pv matters for a pair, so the scaling does not affect any result here.
Unclassified balance sheets (banks, insurers): working capital change is set to 0 and current items to 0.
A figure whose quote is not found in the cited document is treated as missing; a variable with a missing input
is set to 0 (its sample-neutral value) and listed under 'missing'.
"""
import json
import math
import sys

from experiment.audit_v5.store import ROOT, doc_text
from experiment.audit_v5.verify import check_claim, numbers


def near_ok(case, v):
    """a short table quote passes if the figure itself is printed within 6 lines of the cited line (tables put label and figures on separate lines)"""
    try:
        _, lines = doc_text(case, v.get("doc_id"))
    except SystemExit:
        return False
    ln = int(v.get("line") or 0)
    want = numbers(f"{abs(float(v['value'])):,.0f}") | numbers(str(v["value"]))
    return bool(ln) and bool(want & numbers(" ".join(lines[max(0, ln - 7):ln + 6])))

WIN = dict(rsst_acc=(-1, 1), ch_rec=(-0.5, 0.5), ch_inv=(-0.5, 0.5), soft_assets=(0, 1), ch_cs=(-1, 2), ch_roa=(-1, 1))
COEF = dict(rsst_acc=0.790, ch_rec=2.518, ch_inv=1.191, soft_assets=1.979, ch_cs=0.171, ch_roa=-0.932, issue=1.029)


def load(case, run):
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/fscore_inputs.json"))
    vals, bad = {}, []
    for item, years in d.get("items", {}).items():
        for y, v in (years or {}).items():
            if not isinstance(v, dict) or v.get("value") is None:
                continue
            rec = {"id": f"{item}:{y}", "kind": "figure", "doc_id": v.get("doc_id"), "line": v.get("line"),
                   "quote": v.get("quote"), "value": v.get("value")}
            if check_claim(case, rec)["status"] == "pass" or near_ok(case, v):
                vals[(item, int(y))] = float(v["value"])
            else:
                bad.append(f"{item}:{y}")
    return vals, bad


def compute(case, run):
    t = json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"]
    v, bad = load(case, run)
    miss = set()

    def g(item, y, zero_ok=False):
        x = v.get((item, y))
        if x is None:
            if not zero_ok:
                miss.add(f"{item}:{y}")
            return 0.0
        return x

    classified = all((k, y) in v for k in ("current_assets", "current_liabilities") for y in (t, t - 1))

    def parts(y):
        ta, tl = g("total_assets", y), g("total_liabilities", y)
        cash, sti = g("cash_and_short_term_investments", y), g("short_term_investments", y, True)
        ca = g("current_assets", y, True) if classified else 0.0
        cl = g("current_liabilities", y, True) if classified else 0.0
        dcl, ltd = g("debt_in_current_liabilities", y, True), g("long_term_debt", y, True)
        inv_adv, pref = g("investments_and_advances", y, True), g("preferred_stock", y, True)
        wc = ((ca - cash) - (cl - dcl)) if classified else 0.0
        nco = (ta - ca - inv_adv) - (tl - cl - ltd)
        fin = (sti + inv_adv) - (ltd + dcl + pref)
        return wc, nco, fin

    def avg_ta(y):
        return (g("total_assets", y) + g("total_assets", y - 1)) / 2 or float("nan")

    (wc1, nco1, fin1), (wc0, nco0, fin0) = parts(t), parts(t - 1)
    ata = avg_ta(t)
    x = {}
    x["rsst_acc"] = ((wc1 - wc0) + (nco1 - nco0) + (fin1 - fin0)) / ata
    x["ch_rec"] = (g("receivables", t) - g("receivables", t - 1)) / ata
    x["ch_inv"] = (g("inventory", t, True) - g("inventory", t - 1, True)) / ata
    x["soft_assets"] = (g("total_assets", t) - g("ppe_net", t, True) - g("cash_and_short_term_investments", t)) / \
        (g("total_assets", t) or float("nan"))
    cs1 = g("sales", t) - (g("receivables", t) - g("receivables", t - 1))
    cs0 = g("sales", t - 1) - (g("receivables", t - 1) - g("receivables", t - 2))
    sales_ok = all((("sales", y) in v) for y in (t, t - 1))
    x["ch_cs"] = (cs1 - cs0) / cs0 if (cs0 and sales_ok) else float("nan")
    x["ch_roa"] = g("net_income", t) / ata - g("net_income", t - 1) / avg_ta(t - 1)
    x["issue"] = 1.0 if (g("stock_issued", t, True) > 0 or g("debt_issued", t, True) > 0) else 0.0
    for k in x:
        if x[k] != x[k] or abs(x[k]) == float("inf"):          # NaN or inf from a missing denominator
            x[k] = 0.0
            miss.add(f"{k}:undefined")
    # winsorize: a ratio far outside the range seen in Dechow et al.'s sample is an extraction artefact
    # (tiny or missing denominator), so each continuous variable is held to a fixed range (round 10 revision)
    for k, (lo, hi) in WIN.items():
        if not lo <= x[k] <= hi:
            x[k] = min(hi, max(lo, x[k]))
            miss.add(f"{k}:winsorized")
    pv = -7.893 + sum(COEF[k] * x[k] for k in COEF)
    f = (math.exp(pv) / (1 + math.exp(pv))) / 0.0037
    out = dict(case=case, fy=t, classified=classified, vars=x, pv=pv, fscore=f,
               missing=sorted(miss), quote_failed=sorted(bad))
    json.dump(out, open(f"{ROOT}/{case}/runs/{run}/fscore.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    run = sys.argv[1]
    for c in sys.argv[2:]:
        o = compute(c, run)
        print(c, "F", round(o["fscore"], 3), "pv", round(o["pv"], 3), "missing", len(o["missing"]),
              "quote_failed", len(o["quote_failed"]))
