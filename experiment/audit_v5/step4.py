"""New Step 4 scoring: per-issue evidence form filled by an LLM, scored by code (pre-reg pilot_design.md §24)."""
import json, math, sys, csv

ROOT = "data/audit_v5"
MULT = {"trigger": 3.0, "contradiction": 3.0,
        "explanation": {"management_only": 2.0, "none": 1.5, "verifiable": 0.5},
        "direction": {"favorable": 1.0, "unclear": 1.0, "unfavorable": 0.3}}
GATE_ASSETS, GATE_PRETAX, FLOOR = 0.005, 0.05, 0.5


def num(x):
    try:
        return abs(float(x))
    except (TypeError, ValueError):
        return None


def issue_score(it, ta, pt):
    if it.get("self_corrected"):
        return None, "self_corrected"
    a = it.get("amount") or {}
    amt = num(a.get("high_usd")) if a.get("unquantifiable") else num(a.get("mid_usd"))
    if amt is None:
        amt = num(a.get("high_usd"))
    if amt is None:
        return None, "no_amount"
    ok = (ta and amt >= GATE_ASSETS * ta) or (pt and amt >= GATE_PRETAX * pt)
    if not ok:
        return None, "immaterial"
    s = 1.0
    if (it.get("trigger") or {}).get("present"):
        s *= MULT["trigger"]
    s *= MULT["explanation"].get((it.get("explanation") or {}).get("type"), 1.0)
    if (it.get("contradiction") or {}).get("present"):
        s *= MULT["contradiction"]
    s *= MULT["direction"].get(it.get("direction"), 1.0)
    return s, "scored"


def firm(case, run, name):
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/step4/{name}.json"))
    ta, pt = num(d.get("total_assets_usd")), num(d.get("pretax_income_usd"))
    rows = []
    for it in d.get("issues", []):
        s, why = issue_score(it, ta, pt)
        rows.append((s, why, it.get("issue", "")[:80]))
    scores = sorted([r[0] for r in rows if r[0] is not None], reverse=True)
    return scores, rows


def compare(sf, sc):
    for i in range(max(len(sf), len(sc))):
        a = sf[i] if i < len(sf) else 0.0
        b = sc[i] if i < len(sc) else 0.0
        if a != b:
            return 1.0 if a > b else 0.0
    return 0.5


if __name__ == "__main__":
    # pairs <name> <pv_csv> f:c:run ...
    name, pvcsv = sys.argv[2], sys.argv[3]
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["fraud", "control", "run", "top_fraud", "top_control", "n_scored_fraud", "n_scored_control",
                "form_ok", "p_formF", "formF_ok"])
    for spec in sys.argv[4:]:
        f, c, run = spec.split(":")
        sf, _ = firm(f, run, name)
        sc, _ = firm(c, run, name)
        ok = compare(sf, sc)
        top_f, top_c = max(sf[0] if sf else 0, FLOOR), max(sc[0] if sc else 0, FLOOR)
        lg = math.log(top_f / top_c) + float(pv[f]["pv_fraud"]) - float(pv[f]["pv_control"])
        p = 1 / (1 + math.exp(-lg))
        w.writerow([f, c, run, sf[0] if sf else 0, sc[0] if sc else 0, len(sf), len(sc), ok, round(p, 3),
                    1.0 if p > 0.5 else 0.0 if p < 0.5 else 0.5])
