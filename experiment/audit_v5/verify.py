"""Program part of the v5 check (stage 5) and the score (design: results/audit_v5/pilot_design.md). No model calls.

  python3 -m experiment.audit_v5.verify <case> <run>          # writes runs/<run>/verify.json
  python3 -m experiment.audit_v5.verify score <case> <run> <judge file>

The check is external only: each ledger claim that cites a document must quote text that is in that document
(after whitespace and case are normalized), and every number in the claim's 'value' must appear in the quote or
within 3 lines of the cited line. Nothing is re-judged by a model here; the LLM part of stage 5 only reads the
quoted passage for the claims that pass.
"""
import difflib
import json
import os
import re
import sys

from experiment.audit_v5.store import ROOT, doc_text, ledger_path

W_ACH = {1: 1.0, 2: 0.6, 3: 0.3}
YN = {"yes": 1.0, "partly": 0.5, "no": 0.0}


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[|—–\-]", " ", s or "")).strip().lower()


def numbers(s):
    return {re.sub(r"[,\$]", "", x).rstrip(".") for x in re.findall(r"\$?\d[\d,]*\.?\d*", s or "") if len(x) > 1}


def check_claim(case, r):
    if r["kind"] in ("computation", "expectation", "contradiction") and not r.get("doc_id"):
        return {"id": r["id"], "status": "program", "why": "no document cited"}
    try:
        d, lines = doc_text(case, r["doc_id"])
    except SystemExit:
        return {"id": r["id"], "status": "fail", "why": "document not in store"}
    q = norm(r.get("quote"))
    text = norm(" ".join(lines))
    if len(q) < 8:
        return {"id": r["id"], "status": "fail", "why": "quote too short"}
    if q in text:
        found = True
    else:                                                # tolerate table spacing: best fuzzy window
        sm = difflib.SequenceMatcher(None, text, q, autojunk=False)
        m = sm.find_longest_match(0, len(text), 0, len(q))
        found = m.size >= 0.9 * len(q)
    if not found:
        return {"id": r["id"], "status": "fail", "why": "quote not found in the cited document"}
    want = numbers(str(r.get("value", "")))
    if want:
        ln = int(r.get("line") or 0)
        near = " ".join(lines[max(0, ln - 4):ln + 3]) if ln else ""
        have = numbers(r.get("quote", "")) | numbers(near)
        missing = sorted(want - have)
        if missing:
            return {"id": r["id"], "status": "fail", "why": f"numbers not in quote or cited lines: {missing}"}
    return {"id": r["id"], "status": "pass", "why": ""}


def verify(case, run):
    path = ledger_path(case, run)
    rows = [json.loads(l) for l in open(path)]
    res = [check_claim(case, r) for r in rows]
    out = {"n": len(res), "pass": sum(x["status"] == "pass" for x in res),
           "fail": sum(x["status"] == "fail" for x in res), "program": sum(x["status"] == "program" for x in res),
           "claims": res}
    json.dump(out, open(os.path.join(os.path.dirname(path), "verify.json"), "w"), indent=1)
    print(f"{case} {run}: {out['pass']} pass, {out['fail']} fail, {out['program']} program-only, of {out['n']}")
    return out


def flag_score(f):
    """Second-version judge: 0.4 material + 0.3 (1 - explained) + 0.3 favorable."""
    return 0.4 * YN.get(f.get("material"), 0) + 0.3 * (1 - YN.get(f.get("explained"), 1)) \
        + 0.3 * YN.get(f.get("favorable"), 0)


def score2(judges):
    """S2 = mean over the judge runs of the mean of the two highest flag scores (design section 10)."""
    vals = []
    for j in judges:
        fs = sorted((flag_score(f) for f in j.get("flags") or []), reverse=True)[:2]
        vals.append(sum(fs) / 2 if fs else 0.0)
    return round(sum(vals) / len(vals), 3) if vals else 0.0, [round(v, 3) for v in vals]


def score(judge):
    """S = max over the top issues of (0.4 M + 0.4 C + 0.2 D) x w_ACH (design, scoring section).
    Without an ACH ranking (the no-ACH control) w_ACH = 1."""
    best = 0.0
    for it in (judge.get("top_issues") or [])[:2]:
        s = 0.4 * YN.get(it.get("material"), 0) + 0.4 * YN.get(it.get("contradicted_by_independent"), 0) \
            + 0.2 * YN.get(it.get("deliberate"), 0)
        best = max(best, s)
    rank = (judge.get("ach") or {}).get("fraud_rank")
    w = W_ACH.get(rank, 1.0) if rank else 1.0
    return round(best * w, 4)


def main():
    if sys.argv[1] == "score":
        case, run, jf = sys.argv[2:5]
        j = json.load(open(jf))
        print(score(j))
    else:
        verify(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
