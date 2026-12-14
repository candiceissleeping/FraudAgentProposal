"""Cross-document contradiction checker: program check and score (pilot_design.md section 20). No model calls.

  python3 -m experiment.audit_v5.contra check <case> <run>      # writes runs/<run>/contra_checked.json
  python3 -m experiment.audit_v5.contra pairs <run> f:c [f:c ...]  # pair table on stdout (csv)

An item counts toward C when
  1. both quotes are found in their cited documents and each printed value appears in its quote or within 3 lines,
  2. the agent did not mark it explained,
  3. the difference |a*mult_a - b*mult_b| is at least 1% of the item and material:
     >= 0.5% of fiscal-T total assets or >= 1% of fiscal-T revenue (from runs/v9/fscore_inputs.json),
  4. it is not a duplicate of an item already counted (same two values after scaling).
"""
import json
import sys

from experiment.audit_v5.store import ROOT, doc_text
from experiment.audit_v5.verify import norm, numbers

import difflib


def found(case, doc_id, quote):
    try:
        _, lines = doc_text(case, doc_id)
    except SystemExit:
        return False, None
    q, text = norm(quote), norm(" ".join(lines))
    if len(q) < 4:
        return False, lines
    if q in text:
        return True, lines
    sm = difflib.SequenceMatcher(None, text, q, autojunk=False)
    m = sm.find_longest_match(0, len(text), 0, len(q))
    return m.size >= 0.9 * len(q), lines


def side_ok(case, s):
    ok, lines = found(case, s.get("doc_id"), s.get("quote", ""))
    if not ok:
        return False, "quote not found"
    v = s.get("value")
    if v is None:
        return False, "no value"
    want = {str(v).rstrip("0").rstrip(".") if "." in str(v) else str(v)}
    ln = int(s.get("line") or 0)
    near = " ".join(lines[max(0, ln - 4):ln + 3]) if ln else ""
    have = {h.rstrip("0").rstrip(".") if "." in h else h for h in numbers(s.get("quote", "")) | numbers(near)}
    have |= {h.lstrip("0") or "0" for h in have}
    w = next(iter(want)).lstrip("-")
    if w not in have and str(abs(float(v))).rstrip("0").rstrip(".") not in have:
        return False, f"value {v} not in quote or nearby lines"
    return True, ""


def scale(case):
    d = json.load(open(f"{ROOT}/{case}/runs/v9/fscore_inputs.json"))
    t = str(json.load(open(f"{ROOT}/{case}/runs/v9/fscore.json"))["fy"])
    it = d.get("items", d)
    g = lambda k: ((it.get(k) or {}).get(t) or {}).get("value")
    return g("total_assets"), g("sales")


def check(case, run):
    out = json.load(open(f"{ROOT}/{case}/runs/{run}/contra.json"))
    ta, rev = scale(case)
    rows, seen = [], set()
    for i, r in enumerate(out.get("items", [])):
        a, b = r.get("a", {}), r.get("b", {})
        oka, wa = side_ok(case, a)
        okb, wb = side_ok(case, b)
        try:
            va, vb = float(a["value"]) * float(a.get("mult", 1)), float(b["value"]) * float(b.get("mult", 1))
        except (TypeError, ValueError, KeyError):
            va = vb = None
        diff = abs(va - vb) if va is not None else None
        rel = diff / max(abs(va), abs(vb)) if diff and max(abs(va), abs(vb)) else 0
        mat_ta = diff / ta if diff is not None and ta else None
        mat_rev = diff / rev if diff is not None and rev else None
        material = bool((mat_ta or 0) >= 0.005 or (mat_rev or 0) >= 0.01)
        key = (round(va or 0), round(vb or 0))
        dup = key in seen
        counts = oka and okb and not r.get("explained") and rel >= 0.01 and material and not dup
        if counts:
            seen.add(key)
        rows.append({"i": i, "type": r.get("type"), "item": r.get("item"), "a_ok": oka, "b_ok": okb,
                     "why": "; ".join(x for x in (wa, wb) if x), "explained": bool(r.get("explained")),
                     "diff": diff, "rel": round(rel, 4), "pct_ta": mat_ta and round(mat_ta, 5),
                     "pct_rev": mat_rev and round(mat_rev, 5), "material": material, "dup": dup, "counts": counts})
    res = {"case": case, "run": run, "n_items": len(rows), "C": sum(x["counts"] for x in rows),
           "verified": sum(x["a_ok"] and x["b_ok"] for x in rows),
           "verified_unexplained": sum(x["a_ok"] and x["b_ok"] and not x["explained"] for x in rows),
           "total_assets": ta, "revenue": rev, "items": rows}
    json.dump(res, open(f"{ROOT}/{case}/runs/{run}/contra_checked.json", "w"), indent=1)
    return res


def fscore_ok(f, c):
    pf = json.load(open(f"{ROOT}/{f}/runs/v9/fscore.json"))["pv"]
    pc = json.load(open(f"{ROOT}/{c}/runs/v9/fscore.json"))["pv"]
    return pf > pc


def pairs(run, specs):
    print("fraud,control,C_fraud,C_control,contra_score,fscore_ok,contraF_ok")
    for s in specs:
        f, c = s.split(":")
        cf = json.load(open(f"{ROOT}/{f}/runs/{run}/contra_checked.json"))["C"]
        cc = json.load(open(f"{ROOT}/{c}/runs/{run}/contra_checked.json"))["C"]
        sc = 1.0 if cf > cc else 0.5 if cf == cc else 0.0
        fo = fscore_ok(f, c)
        cfok = cf > cc if cf != cc else fo
        print(f"{f},{c},{cf},{cc},{sc},{fo},{cfok}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "check":
        r = check(a[1], a[2])
        print(a[1], "items", r["n_items"], "verified", r["verified"], "C", r["C"])
    elif a[0] == "pairs":
        pairs(a[1], a[2:])
