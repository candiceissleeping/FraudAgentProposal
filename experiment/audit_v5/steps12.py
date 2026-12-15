"""Simplest-first Step 1 (find risks, PCAOB AS 2110) and Step 2 (imagine the fraud, AS 2401), placed before the
table-based judge (judge_simple.py). Same documents as the tables: fiscal-t 10-K, fiscal-t 10-Qs, fiscal-(t-1) 10-K.

  python3 -m experiment.audit_v5.steps12 prompt 1 <case> <run>     # Step 1 prompt  -> tables/step1.json
  python3 -m experiment.audit_v5.steps12 prompt 2 <case> <run>     # Step 2 prompt  -> tables/step2.json
  python3 -m experiment.audit_v5.steps12 check <case> <run>        # program checks -> tables/steps12_checked.json, .md

Step 1 (agent): company profile, how revenue is recognised, main estimates, 3-6 high-risk accounts, each tied to a
  category of the reference list (COSO 2010 fraud study; ACFE fraud tree, financial-statement branch, both the
  overstatement and the understatement side) and to quotes. It also sees the program signals.
Step 2 (agent): 3-6 fraud hypotheses (account, category, direction, footprint the filings would show, evidence that
  would refute it; at least one that understates earnings), and a company-level fraud-triangle table (Cressey 1953;
  AS 2401): pressure and opportunity items, each yes/no/not_in_documents with quotes.
Program: format; every high-risk account has at least one hypothesis; at least one understatement hypothesis; every
  quote checked against the store; a triangle item counts as 'yes' only if at least one of its quotes passes.
"""
import json
import os
import sys

from experiment.audit_v5.judge_simple import fy, tdir
from experiment.audit_v5.store import ROOT
from experiment.audit_v5.tables import quarter_docs
from experiment.audit_v5.verify import check_claim

REFERENCE = """Reference list of fraud categories (use the codes):
 Overstating earnings or net assets (ACFE fraud tree; COSO 2010 found revenue fraud in 61% and asset overstatement \
in 51% of SEC fraud cases 1998-2007):
  R1 fictitious revenue; R2 premature revenue / cut-off (bill-and-hold, side letters, channel stuffing); \
R3 improper asset valuation: inventory (incl. work in process, costs capitalised into inventory, obsolete stock); \
R4 improper asset valuation: receivables (uncollectible, fictitious); R5 other asset valuation (goodwill, PP&E, \
capitalised costs, investments); R6 concealed liabilities and expenses (unrecorded, too-small reserves, expenses \
capitalised); R7 improper disclosure (related parties, contingencies, going concern).
 Understating earnings (ACFE understatement branch; smoothing, cookie-jar reserves):
  U1 understated revenue or deferral of revenue into a later period; U2 overstated liabilities and expenses \
(excess reserves, accruals to be released later); U3 asset undervaluation (excess write-downs, big bath); \
U4 improper disclosure that hides a later reversal."""

CMDS = """Use ONLY these commands (Bash), and only on these documents: {docs}
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} outline <doc_id>`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} search "words" --docs {doc_csv} [--max 20]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 150]`
  and `cat` for the input files named below, and `python3 -c` to write the output. Do not open any other file, do \
not use the web, and do not try to work out which real company this is. A quote must be copied EXACTLY from read \
output (one line or part of a line, at most 300 characters), with its doc_id and line number."""

STEP1 = """Your step: Step 1, identify risks of material misstatement (PCAOB AS 2110), for a U.S.-listed company \
(industry: {sic}), fiscal {t}. Company names, people and places are pseudonymized.
""" + CMDS + """
Input files: {sig} (program signals and the quarterly and nonfinancial tables; read it first).

Do: understand how this company makes money and which figures depend most on management's judgement. Read the \
business section, MD&A, critical accounting policies / estimates and the notes on revenue, inventory, receivables \
and reserves of 10K_FY{t} selectively.
""" + REFERENCE + """

Write ONE JSON file {out} (use python3) with keys:
{{"profile": "4-6 sentences: business, customers, how and when revenue is recognised, main estimates", \
"revenue_recognition": {{"text": "", "evidence": [{{"doc_id": "", "line": 0, "quote": ""}}]}}, \
"key_estimates": [{{"estimate": "", "evidence": [{{"doc_id": "", "line": 0, "quote": ""}}]}}], \
"risks": [{{"id": "K1", "account": "", "categories": ["R3"], "why": "why this account is at risk here", \
"signal_ids": ["SQ4"], "evidence": [{{"doc_id": "", "line": 0, "quote": ""}}]}}]}}
Give 3 to 6 risks, most important first. Do not conclude whether there is fraud. \
Your final reply is one line: "done: output {out}"."""

STEP2 = """Your step: Step 2, consider how fraud could have been committed (PCAOB AS 2401, brainstorming and fraud \
risk factors), for a U.S.-listed company (industry: {sic}), fiscal {t}. Company names, people and places are \
pseudonymized.
""" + CMDS + """
Input files: {sig} (program signals and tables) and {s1} (Step 1: risk profile with high-risk accounts K1..). \
Read both first.
""" + REFERENCE + """

Do two things.
A. Hypotheses: 3 to 6 specific ways the fiscal-{t} statements could have been misstated on purpose. Every Step 1 \
risk (K1..) must be covered by at least one hypothesis. At least one hypothesis must UNDERSTATE earnings (U1-U4). \
Each names the account, the category code, the direction, the footprint the filings would show if it were true \
(which figures, which quarter, which note), and the evidence that would refute it.
B. Fraud-triangle table (Cressey 1953; AS 2401 fraud risk factors), company level. For each item answer yes, no \
or not_in_documents, with quotes for yes and no:
  pressure: P1 operating losses or falling margins; P2 debt covenants close to breach, or borrowing that depends \
on receivables or inventory; P3 need for new financing or an equity / debt issue in or right after the year; \
P4 results that just meet or beat a target, guidance or the prior year; P5 management pay tied to earnings or \
stock price.
  opportunity: O1 significant related-party transactions; O2 large estimates that are hard to verify; O3 a \
material weakness or significant deficiency in internal control; O4 a change of auditor; O5 board dominated by \
management (e.g. CEO is also chair, few independent directors).
Write ONE JSON file {out} (use python3) with keys:
{{"hypotheses": [{{"id": "H1", "risk_ids": ["K1"], "account": "", "category": "R3", \
"direction": "overstate_earnings|understate_earnings", "mechanism": "", "footprint": "", "refuted_by": "", \
"signal_ids": []}}], \
"triangle": {{"P1": {{"answer": "yes|no|not_in_documents", "note": "", \
"evidence": [{{"doc_id": "", "line": 0, "quote": ""}}]}}, "P2": {{...}}, "P3": {{...}}, "P4": {{...}}, \
"P5": {{...}}, "O1": {{...}}, "O2": {{...}}, "O3": {{...}}, "O4": {{...}}, "O5": {{...}}}}}}
Do not conclude whether there is fraud. Your final reply is one line: "done: output {out}"."""

TRIANGLE = {"P1": "operating losses / falling margins", "P2": "covenants or receivable/inventory-based borrowing",
            "P3": "need for new financing", "P4": "just meets a target or prior year", "P5": "pay tied to earnings",
            "O1": "related-party transactions", "O2": "hard-to-verify estimates", "O3": "control weakness",
            "O4": "auditor change", "O5": "board dominated by management"}


def docs(case, t):
    return [d["doc_id"] for d in quarter_docs(case, t)] + [f"10K_FY{t}", f"10K_FY{t - 1}"]


def prompt(step, case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    ds = docs(case, t)
    kw = dict(case=case, t=t, sic=meta["sic_desc"], docs=", ".join(ds), doc_csv=",".join(ds),
              sig=f"{tdir(case, run)}/signals.md", s1=f"{tdir(case, run)}/step1.json",
              agent=f"step{step}", out=f"{tdir(case, run)}/step{step}.json")
    return (STEP1 if step == "1" else STEP2).format(**kw)


def q_ok(case, e):
    r = check_claim(case, {"id": "q", "kind": "narrative", "doc_id": e.get("doc_id"), "line": e.get("line"),
                           "quote": e.get("quote"), "value": ""})
    e["check"] = r["status"]
    return r["status"] == "pass"


def check(case, run):
    d = tdir(case, run)
    s1, s2 = json.load(open(f"{d}/step1.json")), json.load(open(f"{d}/step2.json"))
    n_ok = n_bad = 0

    def walk(evs):
        nonlocal n_ok, n_bad
        good = 0
        for e in evs or []:
            if q_ok(case, e):
                n_ok += 1
                good += 1
            else:
                n_bad += 1
        return good

    walk((s1.get("revenue_recognition") or {}).get("evidence"))
    for k in s1.get("key_estimates", []):
        walk(k.get("evidence"))
    for r in s1.get("risks", []):
        r["quotes_ok"] = walk(r.get("evidence"))
    tri = {}
    for code, item in (s2.get("triangle") or {}).items():
        g = walk(item.get("evidence"))
        ans = item.get("answer")
        tri[code] = "yes" if ans == "yes" and g else ("yes, no valid quote: not counted" if ans == "yes" else ans)
    hyps = s2.get("hypotheses", [])
    risk_ids = [r["id"] for r in s1.get("risks", [])]
    uncovered = [k for k in risk_ids if not any(k in h.get("risk_ids", []) for h in hyps)]
    under = [h["id"] for h in hyps if h.get("direction") == "understate_earnings"]
    problems = []
    if not 3 <= len(s1.get("risks", [])) <= 6:
        problems.append(f"Step 1 has {len(s1.get('risks', []))} risks (want 3-6)")
    if not 3 <= len(hyps) <= 6:
        problems.append(f"Step 2 has {len(hyps)} hypotheses (want 3-6)")
    if uncovered:
        problems.append(f"risks without a hypothesis: {uncovered}")
    if not under:
        problems.append("no understatement hypothesis")
    out = dict(step1=s1, step2=s2, triangle_counted=tri, problems=problems, quotes_pass=n_ok, quotes_fail=n_bad)
    json.dump(out, open(f"{d}/steps12_checked.json", "w"), indent=1)
    md = [f"# {case}: Step 1 and Step 2 (program-checked; run {run})", "",
          f"Quotes: {n_ok} pass, {n_bad} fail. Format problems: {'; '.join(problems) or 'none'}.", "",
          "## Step 1 risk profile", "", s1.get("profile", ""), "",
          "| id | account | categories | why | signals | quotes ok |", "|---|---|---|---|---|---|"]
    md += [f"| {r['id']} | {r['account']} | {', '.join(r.get('categories', []))} | {r.get('why', '')} | "
           f"{', '.join(r.get('signal_ids', []))} | {r.get('quotes_ok', 0)}/{len(r.get('evidence') or [])} |"
           for r in s1.get("risks", [])]
    md += ["", "## Step 2 hypotheses", "", "| id | risks | account | category | direction | mechanism | footprint | refuted by |",
           "|---|---|---|---|---|---|---|---|"]
    md += [f"| {h['id']} | {', '.join(h.get('risk_ids', []))} | {h.get('account', '')} | {h.get('category', '')} | "
           f"{h.get('direction', '')} | {h.get('mechanism', '')} | {h.get('footprint', '')} | {h.get('refuted_by', '')} |"
           for h in hyps]
    md += ["", "## Fraud triangle (counted = answer yes with at least one valid quote)", "",
           "| item | meaning | agent answer | counted | note |", "|---|---|---|---|---|"]
    for code, meaning in TRIANGLE.items():
        it = (s2.get("triangle") or {}).get(code, {})
        md.append(f"| {code} | {meaning} | {it.get('answer', '—')} | {tri.get(code, '—')} | {it.get('note', '')} |")
    open(f"{d}/steps12.md", "w").write("\n".join(md) + "\n")
    print(f"{case}: quotes {n_ok} pass {n_bad} fail; problems: {problems or 'none'}; "
          f"triangle yes: {[k for k, v in tri.items() if v == 'yes']}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "prompt":
        print(prompt(a[1], a[2], a[3]))
    elif a[0] == "check":
        check(a[1], a[2])
