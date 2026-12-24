"""FY2010 unpaired comparison: FraudDebate (replicated) vs direct LLM vs her agent on the same firms.

Same fusion as fuse.py, per firm; a packet may lack the quant part (firm not in the Bao panel) or the narrative part.
Scores are compared by AUC (ties count half) on: main = random30 + 5 fraud cases, all = 50 rows, quant = firms with a quant score.

  python3 -m experiment.fraud_debate.fy2010_fuse results/fraud_debate/fy2010/rows.json
"""
import csv
import json
import math
import os
import sys

PK = "results/fraud_debate/fy2010/packets"
LLM = "results/fraud_debate/fy2010/llm"
OUT = "results/fraud_debate/fy2010/scores.csv"
RHO = 0.5


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def firm(case):
    pk = json.load(open(os.path.join(PK, case + ".json")))
    q, n = pk.get("quant"), pk.get("narrative")
    ids = ({e["id"] for e in q["evidence"]} if q else set()) | ({e["id"] for e in n["evidence"]} if n else set())
    ex = {r: json.load(open(os.path.join(LLM, f"{case}_{r}_r1.json"))) for r in ("A", "B")}
    w = num = 0.0
    for e in ex.values():
        cl = e["claims"]
        g = sum(1 for c in cl if c["evidence_ids"] and all(i in ids for i in c["evidence_ids"])) / max(1, len(cl))
        e["grounded"] = g
        wi = float(e["confidence"]) * g
        w += wi
        num += wi * float(e["p_fraud"])
    debate = num / w if w else (float(ex["A"]["p_fraud"]) + float(ex["B"]["p_fraud"])) / 2
    contra = sum(float(a["strength"]) * float(b["strength"]) for a in ex["A"]["claims"] for b in ex["B"]["claims"]
                 if a["construct"] == b["construct"] and int(a["direction"]) * int(b["direction"]) < 0)
    parts = [logit(debate)] + ([logit(q["score"])] if q else []) + ([logit(n["score"])] if n else [])
    return {"quant": q["score"] if q else None, "narr": n["score"] if n else None, "debate": debate,
            "gap": abs(float(ex["A"]["p_fraud"]) - float(ex["B"]["p_fraud"])), "contra": contra,
            "fused": sum(parts) / len(parts) - RHO * contra,
            "recognized": bool(ex["A"].get("recognized_company") or ex["B"].get("recognized_company"))}


def auc(rows, k):
    rows = [r for r in rows if r.get(k) is not None]
    pos = [r[k] for r in rows if r["y"] == 1]
    neg = [r[k] for r in rows if r["y"] == 0]
    if not pos or not neg:
        return None, len(pos), len(neg)
    s = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return s / (len(pos) * len(neg)), len(pos), len(neg)


def rank(rows, k, case):
    v = {r["case"]: r[k] for r in rows if r.get(k) is not None}
    if case not in v:
        return None
    x = v[case]
    hi = sum(1 for u in v.values() if u > x)
    eq = sum(1 for u in v.values() if u == x)
    return f"{hi + 1}" if eq == 1 else f"{hi + 1}-{hi + eq}", len(v)


def main(rows_path):
    base = json.load(open(rows_path))
    rows = []
    for b in base:
        r = {"case": b["case"], "y": int(b["y"]), "src": b["src"], "agent": b.get("agent"), "direct": b.get("direct")}
        if os.path.exists(os.path.join(LLM, b["case"] + "_A_r1.json")):  # f07, s12, s13: no quant or MD&A data, not run
            r.update(firm(b["case"]))
        rows.append(r)
    keys = ["case", "y", "src", "direct", "agent", "fused", "debate", "quant", "narr", "contra", "gap", "recognized"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    sets = {"main": [r for r in rows if r["src"] != "f20_control"],
            "all": rows,
            "with_fd": [r for r in rows if r.get("fused") is not None],
            "with_quant": [r for r in rows if r.get("quant") is not None]}
    res = {}
    for name, rs in sets.items():
        common = [r for r in rs if all(r.get(k) is not None for k in ("direct", "agent", "fused"))]
        res[name] = {k: auc(common, k) for k in ("direct", "agent", "fused", "debate", "quant", "narr")}
        print(name, "n =", len(common), {k: (round(v[0], 3) if v[0] is not None else None, v[1], v[2]) for k, v in res[name].items()})
    for r in rows:
        if r["y"] == 1:
            print(r["case"], {k: rank(sets["main"], k, r["case"]) for k in ("direct", "agent", "fused", "debate", "quant", "narr")})
    print("max executor gap:", max(r["gap"] for r in rows if "gap" in r))
    print("recognized:", [r["case"] for r in rows if r.get("recognized")])
    json.dump({k: {m: v[0] for m, v in d.items()} for k, d in res.items()}, open("results/fraud_debate/fy2010/auc.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
