"""Section 36 (2026-12-19, user: "直接去用這個規則來讓代理人判斷 看原本的結果有沒有變好").

Replaces the Step 4 program score with the section-35 factor rule, applied to ONE firm at a time: an agent reads one
firm's evidence list (evidence.jsonl from Steps 1-3 + signals) and its size, names its (up to) 3 most suspicious
issues and ticks the fixed factor codes for each. It never sees the other firm and makes no pick. The program then
compares the two firms of a pair with the frozen rule: issue score = number of A-codes minus number of B-codes;
firm = (max issue score, sum); larger is the predicted fraud firm; equal = half.

  python3 -m experiment.audit_v5.factor_agent prompt <case> <run>      # prompt text
  python3 -m experiment.audit_v5.factor_agent score <run> <pv_csv> [set]  # set: test (default) | dev | new
"""
import csv
import json
import os
import sys

from experiment.audit_v5.judge_simple import tdir
from experiment.audit_v5.store import ROOT

SETS = {
    "test": ["c004:c035", "c042:c009", "c023:n023", "c029:n029", "c058:n058", "c056:n056", "c059:n059",
             "c016:n016", "c001:c045", "c010:c024", "c040:c046"],
    "dev": ["c007:c012", "c008:c037", "c027:c038", "c031:c021", "c047:c005", "c050:c014", "c055:c025"],
    "new": ["c011:c003", "c013:c030", "c020:c036", "c028:c053", "c033:c006", "c039:c052", "c044:c032",
            "c048:c017", "c049:c041", "c051:c034"],
}
EVALUABLE_OUT = {"c058", "c056", "c040", "c001"}

PROMPT = """You review ONE U.S.-listed company (pseudonymized) for fiscal {t}. Industry: {ind}. You get the evidence \
list an audit team built from its own SEC filings filed up to its fiscal-{t} annual report (10-K, the fiscal-{t} \
10-Qs, the prior 10-K): one JSON record per line, with quotes the program has checked against the filings, \
program-computed signals (SQ: a balance compared with what its driver implies; SX: the same figure differing across \
documents; SB: revenue growth vs nonfinancial measure growth), and the team's risk, hypothesis and hypothesis-test \
notes.
Files (read ONLY these, with cat or python3; no other file, command or web tool; do not try to work out which real \
company this is):
  {ev}   {size} (total assets and pretax income, program-checked, USD)
Task: name the company's (up to) 3 most suspicious issues in its fiscal-{t} statements, and for each tick every \
code below that describes it. Do not give an overall verdict or probability.
A1 the estimated error is large relative to the company's size
A2 management's explanation cannot be checked by an outsider (judgment only, or none)
A3 the same figure differs between documents
A4 a balance moves against its driver (receivables / inventory / reserves vs sales or costs)
A5 an outside event that the accounts do not reflect
A6 a related-party transaction
A7 concentrated at quarter end / fourth quarter, or an unusual quarterly pattern
A8 a reserve, allowance or other estimate changed in the direction that raises income
A9 an accounting policy or method change
A10 a prior figure restated or silently revised
A11 governance signal: auditor or CFO change, control weakness, late filing
A12 business pressure: losses, covenants, financing need, targets
A13 earnings not backed by operating cash flow
A14 the issue is specific and traceable to records (a clear mechanism)
A15 several issues point the same way
B1 common in the company's industry or economic situation
B2 the filings give an explanation an outsider can check
B3 already disclosed or corrected by the company itself
B4 too small to matter
Write ONE JSON file to {out} (use python3):
{{"issues": [{{"account": "the line item", "direction": "income_up|income_down|unclear", "amount_usd": number or \
null, "factors": ["A1", "A14"], "records": ["E012", "SQ3"], "note": "one sentence"}}]}}
Your final reply is one line: "done: output {out}"."""

RED = {f"A{k}" for k in range(1, 16)}
BENIGN = {"B1", "B2", "B3", "B4"}


def prompt(case, run):
    m = json.load(open(f"{ROOT}/{case}/store/case.json"))
    d = tdir(case, run)
    return PROMPT.format(t=m["fiscal_year"], ind=m["sic_desc"], ev=f"{d}/evidence.jsonl", size=f"{d}/size.json",
                         out=f"{d}/factors.json")


def firm(case, run):
    """FROZEN (section 35 rule): issue = #A - #B; firm = (max, sum)."""
    iss = json.load(open(f"{tdir(case, run)}/factors.json")).get("issues", [])
    sc = sorted((len(set(i.get("factors") or []) & RED) - len(set(i.get("factors") or []) & BENIGN) for i in iss),
                reverse=True)
    return (sc[0] if sc else 0, sum(sc))


def score(run, pvcsv, st="test"):
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["pair", "fraud", "control", "fraud_score", "control_score", "rule_ok", "F_ok", "ruleF_ok"])
    tot = {"all": [0.0, 0.0, 0.0], "eval": [0.0, 0.0, 0.0]}
    for p in SETS[st]:
        f, c = p.split(":")
        sf, sc = firm(f, run), firm(c, run)
        ok = 1.0 if sf > sc else 0.0 if sf < sc else 0.5
        Fok = 1.0 if float(pv[f]["pv_fraud"]) > float(pv[f]["pv_control"]) else 0.0
        rF = ok if ok != 0.5 else Fok          # supplementary: F breaks rule ties only
        w.writerow([p.replace(":", "-"), f, c, sf, sc, ok, Fok, rF])
        for k in ("all", "eval"):
            if k == "eval" and (st != "test" or f in EVALUABLE_OUT):
                if st != "test":
                    pass
                else:
                    continue
            tot[k][0] += ok
            tot[k][1] += Fok
            tot[k][2] += rF
    print(f"# {st}: rule / F / rule-then-F = all {tot['all']}, evaluable {tot['eval']}", file=sys.stderr)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "prompt":
        print(prompt(a[1], a[2]))
    elif a[0] == "score":
        score(a[1], a[2], *(a[3:4] or ["test"]))
