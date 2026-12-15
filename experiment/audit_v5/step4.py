"""New Step 4 scoring: per-issue evidence form filled by an LLM, scored by code (pre-reg pilot_design.md §24).

v2 (2026-12-15, user-approved design change, not yet run):
  - merge: issues that cite the same ledger record are merged into one issue; the merged issue keeps the
    highest member score (no merging on similar amounts);
  - contradiction counts only if code verifies both sides: both quotes found in their documents with the value
    in the quote or nearby lines, different documents, same date, same account name (normalized words equal),
    values differ by >= 1% and the difference passes the materiality gate.
v2.1 (2026-12-15, user): both contradiction dates must fall inside the test fiscal year
    (period end of FY t from annual/annual.json, minus one year, exclusive). Env STEP4_GATE=0 (exploratory)
    drops the materiality gate for issues and for contradiction differences.
v2.2 (2026-12-15, user "好 試試"): ties on the top score are broken by the top issue's amount as a share of
    a size base, not by the second-highest issue. Base = max(|pretax income|, 1% of total assets), so loss or
    near-zero-profit firms are not scaled by a tiny denominator (1% of assets ~ a normal pretax return).
    Among top-scored issues the largest amount is used. Still equal -> 0.5. Opt-in with env STEP4_TIE=pct.
DEFAULT (2026-12-15, user "step4 先用最好的"): v1-form setup = gate on, tie-break by second-highest issue,
    fiscal-year date fix and record-based merge kept (test 11: 7/11, +F 7/11 on s4_1 forms).
"""
import json, math, re, sys, csv

ROOT = "data/audit_v5"
MULT = {"trigger": 3.0, "contradiction": 3.0,
        "explanation": {"management_only": 2.0, "none": 1.5, "verifiable": 0.5},
        "direction": {"favorable": 1.0, "unclear": 1.0, "unfavorable": 0.3}}
GATE_ASSETS, GATE_PRETAX, FLOOR = 0.005, 0.05, 0.5
import os
USE_GATE = os.environ.get("STEP4_GATE", "1") != "0"


def material(x, ta, pt):
    if not USE_GATE:
        return True
    return bool((ta and x >= GATE_ASSETS * ta) or (pt and x >= GATE_PRETAX * pt))


def fy_window(case):
    """(start exclusive, end inclusive) ISO dates of the test fiscal year."""
    fy = json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"]
    end = next(r["period"] for r in json.load(open(f"{ROOT}/{case}/annual/annual.json")) if r["fy"] == fy)
    return f"{int(end[:4]) - 1}{end[4:10]}", end[:10]


def num(x):
    try:
        return abs(float(x))
    except (TypeError, ValueError):
        return None


STOP = {"of", "the", "and", "for", "&", "a", "an", "to", "in", "on", "net", "total"}


def acct_words(name):
    w = re.findall(r"[a-z]+", str(name or "").lower())
    out = set()
    for x in w:
        if x in STOP:
            continue
        if x.endswith("ies") and len(x) > 4:
            x = x[:-3] + "y"
        elif x.endswith("s") and not x.endswith("ss") and len(x) > 3:
            x = x[:-1]
        out.add(x)
    return out


def contradiction_ok(case, c, ta, pt):
    """Code check of the contradiction field; returns (ok, reason)."""
    if not c or not c.get("present"):
        return False, "not claimed"
    from experiment.audit_v5.contra import side_ok
    a, b = c.get("a") or {}, c.get("b") or {}
    for k in ("doc_id", "quote", "account", "date", "value"):
        if not a.get(k) or not b.get(k):
            return False, f"missing {k}"
    if a["doc_id"] == b["doc_id"]:
        return False, "same document"
    if str(a["date"]).strip()[:10] != str(b["date"]).strip()[:10]:
        return False, "different date"
    lo, hi = fy_window(case)
    if not (lo < str(a["date"]).strip()[:10] <= hi):
        return False, "outside test year"
    if acct_words(a["account"]) != acct_words(b["account"]) or not acct_words(a["account"]):
        return False, "different account"
    for side in (a, b):
        ok, why = side_ok(case, side)
        if not ok:
            return False, why
    try:
        va = float(a["value"]) * float(a.get("mult") or 1)
        vb = float(b["value"]) * float(b.get("mult") or 1)
    except (TypeError, ValueError):
        return False, "bad value"
    diff = abs(va - vb)
    if not max(abs(va), abs(vb)) or diff / max(abs(va), abs(vb)) < 0.01:
        return False, "difference < 1%"
    if not material(diff, ta, pt):
        return False, "difference immaterial"
    return True, "verified"


def issue_amount(it):
    a = it.get("amount") or {}
    amt = num(a.get("high_usd")) if a.get("unquantifiable") else num(a.get("mid_usd"))
    return amt if amt is not None else num(a.get("high_usd"))


def size_base(ta, pt):
    return max(pt or 0.0, 0.01 * (ta or 0.0)) or None


def issue_score(it, ta, pt, case=None):
    if it.get("self_corrected"):
        return None, "self_corrected"
    a = it.get("amount") or {}
    amt = num(a.get("high_usd")) if a.get("unquantifiable") else num(a.get("mid_usd"))
    if amt is None:
        amt = num(a.get("high_usd"))
    if amt is None:
        return None, "no_amount"
    if not material(amt, ta, pt):
        return None, "immaterial"
    s = 1.0
    if (it.get("trigger") or {}).get("present"):
        s *= MULT["trigger"]
    s *= MULT["explanation"].get((it.get("explanation") or {}).get("type"), 1.0)
    if case is not None:
        if contradiction_ok(case, it.get("contradiction"), ta, pt)[0]:
            s *= MULT["contradiction"]
    elif (it.get("contradiction") or {}).get("present"):        # v1 behaviour (unverified), kept for old runs
        s *= MULT["contradiction"]
    s *= MULT["direction"].get(it.get("direction"), 1.0)
    return s, "scored"


def merge_groups(issues):
    """Union issues that cite at least one common ledger record."""
    parent = list(range(len(issues)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    owner = {}
    for i, it in enumerate(issues):
        for r in set(it.get("records") or []):
            if r in owner:
                parent[find(i)] = find(owner[r])
            else:
                owner[r] = i
    groups = {}
    for i in range(len(issues)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def firm(case, run, name, version=2, base=None):
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/step4/{name}.json"))
    ta, pt = num(d.get("total_assets_usd")), num(d.get("pretax_income_usd"))
    if base is not None:                     # program-checked size base (step4_simple), used for every firm
        ta, pt = num(base[0]), num(base[1])
    issues = d.get("issues", [])
    rows = []
    for it in issues:
        s, why = issue_score(it, ta, pt, case if version >= 2 else None)
        rows.append((s, why, it.get("issue", "")[:80]))
    if version >= 2:
        scores = []
        for g in merge_groups(issues):
            member = [rows[i][0] for i in g if rows[i][0] is not None]
            if member:
                scores.append(max(member))
        scores.sort(reverse=True)
    else:
        scores = sorted([r[0] for r in rows if r[0] is not None], reverse=True)
    return scores, rows


def firm_top(case, run, name):
    """(top score, top issue amount / size base) for the v2.2 tie-break."""
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/step4/{name}.json"))
    ta, pt = num(d.get("total_assets_usd")), num(d.get("pretax_income_usd"))
    scored = [(issue_score(it, ta, pt, case)[0], issue_amount(it)) for it in d.get("issues", [])]
    scored = [x for x in scored if x[0] is not None]
    if not scored:
        return 0.0, 0.0
    top = max(x[0] for x in scored)
    amt = max(x[1] or 0.0 for x in scored if x[0] == top)
    base = size_base(ta, pt)
    return top, (amt / base if base else 0.0)


def compare_pct(tf, tc):
    if tf[0] != tc[0]:
        return 1.0 if tf[0] > tc[0] else 0.0
    if tf[1] != tc[1]:
        return 1.0 if tf[1] > tc[1] else 0.0
    return 0.5


def compare(sf, sc):
    for i in range(max(len(sf), len(sc))):
        a = sf[i] if i < len(sf) else 0.0
        b = sc[i] if i < len(sc) else 0.0
        if a != b:
            return 1.0 if a > b else 0.0
    return 0.5


if __name__ == "__main__":
    # pairs <name> <pv_csv> f:c:run ...   (env STEP4_VERSION=1 for the original scoring)
    import os
    ver = int(os.environ.get("STEP4_VERSION", "2"))
    name, pvcsv = sys.argv[2], sys.argv[3]
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["fraud", "control", "run", "top_fraud", "top_control", "n_scored_fraud", "n_scored_control",
                "form_ok", "p_formF", "formF_ok"])
    for spec in sys.argv[4:]:
        f, c, run = spec.split(":")
        sf, _ = firm(f, run, name, ver)
        sc, _ = firm(c, run, name, ver)
        if os.environ.get("STEP4_TIE", "second") == "second" or ver < 2:
            ok = compare(sf, sc)
        else:
            tf, tc = firm_top(f, run, name), firm_top(c, run, name)
            ok = compare_pct(tf, tc)
        top_f, top_c = max(sf[0] if sf else 0, FLOOR), max(sc[0] if sc else 0, FLOOR)
        lg = math.log(top_f / top_c) + float(pv[f]["pv_fraud"]) - float(pv[f]["pv_control"])
        p = 1 / (1 + math.exp(-lg))
        w.writerow([f, c, run, sf[0] if sf else 0, sc[0] if sc else 0, len(sf), len(sc), ok, round(p, 3),
                    1.0 if p > 0.5 else 0.0 if p < 0.5 else 0.5])
