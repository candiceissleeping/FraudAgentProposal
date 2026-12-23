"""FraudDebate-Agent replication, part 4: grounding check, debate verdict, contradiction penalty, fusion, pair scoring.

- Grounding (paper: DeBERTa NLI entailment): here a claim is grounded if every evidence id it cites exists in the packet.
  Executor weight = confidence x grounded share.
- Debate verdict = weighted mean of the executors' p_fraud (last round run; all 24 firms stopped after round 1, gap < 0.1).
- Contradiction weight = sum over (A claim, B claim) with the same AS 2401 construct and opposite direction of strength_a x strength_b.
- Fusion (paper: softmax reliability weights trained with focal loss): untrainable here (no LLM outputs on training rows), so
  equal-weight mean of available logits (quant, narrative, debate) minus rho x contradiction, rho = 0.5 fixed.
Pair is right if fused score of fraud firm > control (0.5 on ties).

  python3 -m experiment.fraud_debate.fuse
"""
import csv
import json
import math
import os

PK = "results/fraud_debate/packets"
LLM = "results/fraud_debate/llm"
OUT = "results/fraud_debate/fused_pairs.csv"
RHO = 0.5


def logit(p):
    p = min(max(p, 1e-4), 1 - 1e-4)
    return math.log(p / (1 - p))


def firm(case):
    pk = json.load(open(os.path.join(PK, case + ".json")))
    ids = {e["id"] for e in pk["quant"]["evidence"]} | ({e["id"] for e in pk["narrative"]["evidence"]} if pk["narrative"] else set())
    ex = {}
    for r in ("A", "B"):
        rounds = sorted(f for f in os.listdir(LLM) if f.startswith(f"{case}_{r}_r"))
        ex[r] = json.load(open(os.path.join(LLM, rounds[-1])))
    w, num = 0.0, 0.0
    for r, e in ex.items():
        cl = e["claims"]
        g = sum(1 for c in cl if c["evidence_ids"] and all(i in ids for i in c["evidence_ids"])) / max(1, len(cl))
        e["grounded"] = g
        wi = float(e["confidence"]) * g
        w += wi
        num += wi * float(e["p_fraud"])
    debate = num / w if w else (float(ex["A"]["p_fraud"]) + float(ex["B"]["p_fraud"])) / 2
    contra = sum(float(a["strength"]) * float(b["strength"]) for a in ex["A"]["claims"] for b in ex["B"]["claims"]
                 if a["construct"] == b["construct"] and int(a["direction"]) * int(b["direction"]) < 0)
    parts = [logit(pk["quant"]["score"]), logit(debate)] + ([logit(pk["narrative"]["score"])] if pk["narrative"] else [])
    fused = sum(parts) / len(parts) - RHO * contra
    return {"quant": pk["quant"]["score"], "narr": pk["narrative"]["score"] if pk["narrative"] else None, "debate": debate,
            "contra": contra, "fused": fused, "recognized": bool(ex["A"].get("recognized_company") or ex["B"].get("recognized_company")),
            "grounded": (ex["A"]["grounded"] + ex["B"]["grounded"]) / 2}


def ok(a, b):
    return 1.0 if a > b else (0.5 if a == b else 0.0)


def main():
    rows = []
    for p in csv.DictReader(open("results/fraud_debate/bao_pairs_gvkey.csv")):
        f, c = firm(p["fraud_case"]), firm(p["control_case"])
        rows.append({"pair": p["pair"], "fraud": p["fraud_name"], "control": p["control_name"],
                     "debate_fraud": round(f["debate"], 4), "debate_control": round(c["debate"], 4), "debate_ok": ok(f["debate"], c["debate"]),
                     "fused_fraud": round(f["fused"], 3), "fused_control": round(c["fused"], 3), "fused_ok": ok(f["fused"], c["fused"]),
                     "quant_ok": ok(f["quant"], c["quant"]),
                     "contra_fraud": round(f["contra"], 3), "contra_control": round(c["contra"], 3),
                     "recognized": f["recognized"] or c["recognized"]})
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    n = len(rows)
    for k in ("quant_ok", "debate_ok", "fused_ok"):
        print(k, sum(r[k] for r in rows), "/", n)
    print("recognized pairs:", [r["pair"] for r in rows if r["recognized"]])


if __name__ == "__main__":
    main()
