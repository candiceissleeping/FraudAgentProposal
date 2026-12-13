"""Round 10 scoring: issue-centred judge (prompts.py pair2) combined with the F-score as a prior.

python3 -m experiment.audit_v5.judge10 <run> <fraud>:<control> ...

For each pair it reads judge/p10_1..3.json in the fraud firm's folder (fraud = X) and judge/p10_4..5.json in the
control's folder (control = X), turns each into p(fraud firm is the enforcement company), averages them, and adds
the F-score as a prior in log-odds:  logit(p_final) = logit(mean p) + (pv_fraud - pv_control).
pv is the linear predictor of Dechow et al. (2011) model 1, i.e. log-odds, so the difference is the model's
log odds ratio between the two firms. A pair counts as correct when the value is above 0.5.
"""
import json
import math
import os
import sys

from experiment.audit_v5.store import ROOT


PFX = os.environ.get("J10_PREFIX", "p10")


def clip(p):
    return min(0.95, max(0.05, float(p)))


def logit(p):
    return math.log(p / (1 - p))


def score(run, f, c):
    ps = []
    for i in (1, 2, 3):
        ps.append(clip(json.load(open(f"{ROOT}/{f}/runs/{run}/judge/{PFX}_{i}.json"))["p_X"]))
    for i in (4, 5):
        ps.append(1 - clip(json.load(open(f"{ROOT}/{c}/runs/{run}/judge/{PFX}_{i}.json"))["p_X"]))
    pj = sum(ps) / len(ps)
    pvf = json.load(open(f"{ROOT}/{f}/runs/{run}/fscore.json"))["pv"]
    pvc = json.load(open(f"{ROOT}/{c}/runs/{run}/fscore.json"))["pv"]
    pfin = 1 / (1 + math.exp(-(logit(pj) + pvf - pvc)))
    return dict(fraud=f, control=c, run=run, p_runs=[round(p, 2) for p in ps], p_judge=round(pj, 3),
                pv_fraud=round(pvf, 3), pv_control=round(pvc, 3), p_final=round(pfin, 3),
                judge_ok=pj > 0.5, final_ok=pfin > 0.5, fscore_ok=pvf > pvc)


if __name__ == "__main__":
    run = sys.argv[1]
    out = [score(run, *p.split(":")) for p in sys.argv[2:]]
    for o in out:
        print(json.dumps(o))
    print("judge", sum(o["judge_ok"] for o in out), "final", sum(o["final_ok"] for o in out),
          "fscore", sum(o["fscore_ok"] for o in out), "of", len(out))
