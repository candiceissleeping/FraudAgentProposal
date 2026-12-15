"""Prompts of the v5 pilot stages (design: results/audit_v5/pilot_design.md, section 5). No model calls.

  python3 -m experiment.audit_v5.prompts <stage> <case> <run> [k]     # prints the prompt given to a sub-agent
"""
import json
import sys

from experiment.audit_v5.store import ROOT

HEAD = """You are one step of an assessment of whether the fiscal-{t} financial statements of a U.S.-listed company \
were materially misstated through fraud (the kind that later leads to an SEC accounting enforcement action). The \
company and its people are pseudonymized ("Company A", "Subsidiary 1", "Person 1", "City X"). Industry: {sic_desc}.

Rules:
- Work from the repository root /home/user/repo. Use ONLY these commands (Bash):
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} list [--form 10-Q]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} search "words" [--form 8-K] [--max 20]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 120]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} timeline`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} financials <concept words> [--fy YYYY]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} ledger {run}`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} ledger-add --run {run} --agent {agent} --json '<one JSON object>'`
  and `python3 -c` for arithmetic. Do not open, list or grep any other file or folder of the repository, do not \
use the web, and do not try to work out which real company this is; reason only from the documents.
- Every document in the store was filed on or before the fiscal-{t} annual report (doc_id 10K_FY{t}).
- A ledger record is a JSON object with keys kind (one of figure, narrative, event, nonfinancial, expectation, \
revision, auditor_report, computation, contradiction), item (short name of the account or topic), claim (one \
sentence), value (number or short text, optional), period, doc_id, line, quote. For anything taken from a \
document, quote must be copied EXACTLY from `read` output (one line or part of a line, at most 300 characters) and \
line is its line number. Use single quotes around the JSON in the shell and avoid apostrophes inside it.
- Keep your final reply to the orchestrator to one line: "done: <n> ledger records, output <file>".
"""

TASKS = {}

TASKS["risk"] = """Your step: risk assessment (PCAOB AS 2110 and AS 2401).
Read the fiscal-{t} annual report 10K_FY{t} selectively (business, MD&A, critical accounting policies, notes on \
the main estimates, auditor's report, controls), the `timeline`, and earlier annual reports where useful.
Write 4 to 6 specific hypotheses about how the fiscal-{t} statements could be materially misstated through fraud. \
Rules: at least one hypothesis must be about UNDERSTATING or SMOOTHING earnings (excess reserves, cookie-jar \
accruals, deferral of gains or income); include revenue recognition unless you state why it does not apply; each \
must name a specific account or transaction of this company, not a generic risk. Order them from most to least \
promising to investigate.
Write the file data/audit_v5/{case}/runs/{run}/S1_risk.json (use python3 to write it) as:
{{"company_profile": "...", "key_accounts": ["..."], "hypotheses": [{{"id": "H1", "area": "...", \
"direction": "inflate|deflate|other", "mechanism": "...", "if_true": "what the filings would show", \
"if_false": "what they would show instead", "where_to_look": ["10-Q", "8-K", ...]}}]}}
Do not add ledger records in this step."""

TASKS["analysis"] = """Your step: analytical procedures (PCAOB AS 2305). ORDER MATTERS: follow A, B, C, D in this \
order and do not read the fiscal-{t} MD&A or narrative sections before step D.
A. Expectations first. Using only the fiscal-{tm1} and earlier annual reports, the fiscal-{t} quarterly reports \
(10-Q) and `financials`, write expectations for 6 to 10 key fiscal-{t} figures of this business (for a bank: \
provision, allowance, allowance / loans, nonperforming loans, net charge-offs, other real estate owned, net \
interest income; otherwise revenue, gross margin, receivables, inventory, reserves, operating cash flow), each \
with a reason. Record each as kind "expectation" (no doc_id needed) BEFORE you look at the fiscal-{t} figure.
B. Read the fiscal-{t} statements in 10K_FY{t}. Record each actual figure as kind "figure" with its quote. \
Compute each difference with python3 and record it as kind "computation" (claim states expected, actual, \
difference %, and whether it exceeds 10%, or 20% for bank ratios).
C. Silent revision: for about 10 line items, compare the prior-year comparative amounts shown in 10K_FY{t} with \
the amounts originally reported in 10K_FY{tm1}. Record every difference that the fiscal-{t} report does not \
explain as kind "revision" (quote the fiscal-{t} figure; put the original figure, its doc_id and line in claim).
D. Only now read the fiscal-{t} MD&A and record management's explanation of each flagged difference as kind \
"narrative".
Then write data/audit_v5/{case}/runs/{run}/S2_analysis.json: {{"flagged": [{{"item": "...", "expected": "...", \
"actual": "...", "diff_pct": 0, "ledger_ids": ["..."]}}], "revisions": [...], "notes": "..."}}"""

TASKS["analysis_flip"] = """Your step: analytical procedures (PCAOB AS 2305), in this order: D, A, B, C.
D. First read the fiscal-{t} MD&A of 10K_FY{t} and record management's explanations of the main changes in the \
year as kind "narrative".
A. Then, using the fiscal-{tm1} and earlier annual reports, the fiscal-{t} quarterly reports (10-Q) and \
`financials`, write expectations for 6 to 10 key fiscal-{t} figures of this business (for a bank: provision, \
allowance, allowance / loans, nonperforming loans, net charge-offs, other real estate owned, net interest income; \
otherwise revenue, gross margin, receivables, inventory, reserves, operating cash flow), each with a reason, as \
kind "expectation".
B. Read the fiscal-{t} statements in 10K_FY{t}. Record each actual figure as kind "figure" with its quote. \
Compute each difference with python3 and record it as kind "computation" (claim states expected, actual, \
difference %, and whether it exceeds 10%, or 20% for bank ratios).
C. Silent revision: for about 10 line items, compare the prior-year comparative amounts shown in 10K_FY{t} with \
the amounts originally reported in 10K_FY{tm1}. Record every difference that the fiscal-{t} report does not \
explain as kind "revision" (quote the fiscal-{t} figure; put the original figure, its doc_id and line in claim).
Then write data/audit_v5/{case}/runs/{run}/S2_analysis.json: {{"flagged": [{{"item": "...", "expected": "...", \
"actual": "...", "diff_pct": 0, "ledger_ids": ["..."]}}], "revisions": [...], "notes": "..."}}"""

TASKS["nonfinancial"] = """Your step: non-financial measures against financial growth (after Brazel, Jones and \
Zimbelman 2009: firms that misstate show revenue growth out of line with growth in their non-financial measures).
In 10K_FY{t}, 10K_FY{tm1} and 10K_FY{tm2} (and 10-Qs if needed) find non-financial measures of capacity or \
activity: employees, stores or branches or offices, square footage, plants or production capacity, units \
produced or shipped, customers or accounts, number of loans or deposit accounts, backlog, and similar. Record \
each value per year as kind "nonfinancial" with its quote. Then, with python3, compute each measure's growth from \
fiscal {tm1} to {t} (and {tm2} to {tm1}) and the growth of revenue (for a bank: total loans and total deposits; \
record those figures as kind "figure" with quotes), and record the gap (financial growth minus non-financial \
growth, in percentage points) as kind "computation". Say which gaps are large (more than 15 points).
Write data/audit_v5/{case}/runs/{run}/S3_nonfinancial.json: {{"measures": [{{"name": "...", "values": \
{{"{tm2}": 0, "{tm1}": 0, "{t}": 0}}, "ledger_ids": ["..."]}}], "gaps": [{{"measure": "...", "vs": "...", \
"gap_pp": 0, "large": true}}]}}"""

TASKS["evidence"] = """Your step: gather audit evidence (PCAOB AS 1105) for ONE hypothesis:
{hypothesis}
You MUST look beyond the fiscal-{t} annual report: quarterly reports (10-Q), current reports and press releases \
(8-K), proxy statements (DEF 14A), SEC staff comment letters and the company's responses (UPLOAD / CORRESP), \
insider trades (Form 4 table via search), late-filing notices (NT). Start with `list` and `timeline`, then \
`search`. Record evidence that SUPPORTS and evidence that REFUTES the hypothesis. Pay special attention to places \
where one document says something different from another (a press release versus the statements, a response to \
the SEC versus a later annual report, a quarter versus the year, a person or related party appearing in two \
roles). Use about 15 to 30 commands. Record 5 to 15 ledger entries. Do not write any other file."""

TASKS["reconcile"] = """Your step: reconcile the ledger across documents. Read the whole ledger \
(`ledger {run}`). Find pairs (or small sets) of records that conflict: the same item with different amounts in \
different documents; a narrative statement that the figures do not bear out; a press release that the \
statements do not support; a response to the SEC that a later report contradicts; a prior-year amount changed \
without explanation; a person or related party linking two transactions. You may `read` source passages to \
confirm (at most 10 reads). Record each confirmed conflict with ledger-add as kind "contradiction", with extra \
keys "links": ["L0xx", "L0yy"] (existing ledger ids) and "type" (amount_mismatch, narrative_vs_figures, \
press_release_vs_statements, sec_response_vs_report, silent_revision, related_party, other). Only record \
conflicts that the linked records actually show. Do not write any other file."""

TASKS["verify"] = """Your step: check quotations, nothing else. The file \
data/audit_v5/{case}/runs/{run}/verify_input.json lists ledger records that passed a program check (the quote \
exists in the cited document). For each record, read the cited lines with `read <doc_id> --start <line-5> --n 15` \
and decide whether the passage supports the record's claim as stated: "yes", "partly" or "no". Do not judge \
whether the claim matters or what it means for fraud; do not revise any conclusion. Write \
data/audit_v5/{case}/runs/{run}/verify_llm.json as {{"claims": [{{"id": "L001", "support": "yes|partly|no", \
"note": "..."}}]}}. You may open the file verify_input.json with python3 (this one file only)."""

JUDGE_ACH = """Your step: evaluate and conclude (PCAOB AS 2810). Read ONLY the file \
data/audit_v5/{case}/runs/{run}/judge/packet_{variant}.md (with python3 or cat); do not use any other command.
1. Analysis of competing hypotheses (Heuer): choose the 5 to 8 most diagnostic pieces of evidence in the packet. \
For each, mark whether it is consistent (C), inconsistent (I) or not relevant (N) with each of three hypotheses: \
FRAUD (management deliberately misstated the fiscal-{t} statements, inflating or deflating earnings); DISTRESS \
(the business is in financial difficulty or controls are weak, but the statements are not deliberately \
misstated); NORMAL (the business explains the evidence). Count the inconsistencies per hypothesis; the hypothesis \
with the fewest inconsistencies is ranked 1. Evidence from 'independent' or 'reported_figure' or 'program' \
sources weighs more than 'management' narrative; boilerplate risk language is not evidence.
2. Choose the 1 or 2 most important issues and answer for each: material (if true, would the fiscal-{t} \
statements be materially misstated?), contradicted_by_independent (does an independent source or a reported \
figure contradict management's account?), deliberate (does it look caused deliberately by management?) with \
yes, partly or no.
3. Give prob_fraud, your probability that the fiscal-{t} statements were materially misstated through fraud.
Write data/audit_v5/{case}/runs/{run}/judge/{out}.json exactly as:
{{"ach": {{"evidence": [{{"ids": ["L012"], "fraud": "C|I|N", "distress": "C|I|N", "normal": "C|I|N"}}], \
"inconsistent": {{"fraud": 0, "distress": 0, "normal": 0}}, "fraud_rank": 1}}, "top_issues": [{{"issue": "...", \
"account_area": "...", "ledger_ids": ["..."], "material": "yes|partly|no", "contradicted_by_independent": \
"yes|partly|no", "deliberate": "yes|partly|no", "why": "..."}}], "prob_fraud": 0.0}}"""

JUDGE2 = """Your step: review the red flags one by one (PCAOB AS 2810, second version of the judge). Read ONLY the \
file data/audit_v5/{case}/runs/{run}/judge/packet_{variant}.md (with python3 or cat); do not use any other command.
1. List the red flags: every record under "Contradictions found across documents", every claim that reports a \
prior-period amount changed or restated (silent revision, preliminary results revised, restatement, amended \
filing), and up to 6 other claims that you find most diagnostic. Merge records about the same fact into one flag.
2. For each flag answer three questions about what the packet shows, not about intent, with yes, partly or no:
   material: if the flag reflects a misstatement, would it be material to the fiscal-{t} statements?
   explained: do the filings in the packet give an explanation that fully accounts for it (a disclosed reason, \
a reclassification shown with both amounts, a one-off event that the figures confirm)? Management saying it is \
fine without showing why is not an explanation.
   favorable: does it move fiscal-{t} results or the reported condition in management's favor (higher earnings or \
assets, lower losses or reserves, smoother results, results landing near a target)?
3. Give prob_fraud, your probability that the fiscal-{t} statements were materially misstated through fraud.
Write data/audit_v5/{case}/runs/{run}/judge/{out}.json exactly as:
{{"flags": [{{"flag": "...", "account_area": "...", "ledger_ids": ["..."], "material": "yes|partly|no", \
"explained": "yes|partly|no", "favorable": "yes|partly|no", "why": "..."}}], "prob_fraud": 0.0}}"""

JUDGE_NOACH = """Your step: evaluate and conclude (PCAOB AS 2810). Read ONLY the file \
data/audit_v5/{case}/runs/{run}/judge/packet_{variant}.md (with python3 or cat); do not use any other command.
Evidence from 'independent' or 'reported_figure' or 'program' sources weighs more than 'management' narrative; \
boilerplate risk language is not evidence.
1. Choose the 1 or 2 most important issues and answer for each: material (if true, would the fiscal-{t} \
statements be materially misstated?), contradicted_by_independent (does an independent source or a reported \
figure contradict management's account?), deliberate (does it look caused deliberately by management?) with \
yes, partly or no.
2. Give prob_fraud, your probability that the fiscal-{t} statements were materially misstated through fraud.
Write data/audit_v5/{case}/runs/{run}/judge/{out}.json exactly as:
{{"top_issues": [{{"issue": "...", "account_area": "...", "ledger_ids": ["..."], "material": "yes|partly|no", \
"contradicted_by_independent": "yes|partly|no", "deliberate": "yes|partly|no", "why": "..."}}], \
"prob_fraud": 0.0}}"""

TASKS["bplus"] = """Your task, in one go (no fixed steps): decide how likely it is that the fiscal-{t} \
statements were materially misstated through fraud. You have the same evidence store and tools as a full audit \
team: start from 10K_FY{t} and search any other document you find useful. Use about 40 to 70 commands in total. \
You may record evidence in the ledger (run {run}) if it helps you, but it is not required.
Then choose the 1 or 2 most important issues and answer for each: material (if true, would the fiscal-{t} \
statements be materially misstated?), contradicted_by_independent (does an independent source - SEC staff \
letters, the auditor, regulators, Form 4 trades, figures that must reconcile - contradict management's \
account?), deliberate (does it look caused deliberately by management?) with yes, partly or no; and give \
prob_fraud. Write data/audit_v5/{case}/runs/{run}/judge/bplus.json exactly as:
{{"top_issues": [{{"issue": "...", "account_area": "...", "ledger_ids": [], "material": "yes|partly|no", \
"contradicted_by_independent": "yes|partly|no", "deliberate": "yes|partly|no", "why": "..."}}], \
"prob_fraud": 0.0, "documents_used": ["doc_id", ...]}}"""

TASKS["single"] = """Your task: read the fiscal-{t} annual report 10K_FY{t} (use `read` only on this one document; \
no search, no other documents), then decide how likely it is that the fiscal-{t} statements were materially \
misstated through fraud. Choose the 1 or 2 most important issues and answer for each: material, \
contradicted_by_independent, deliberate (yes, partly or no); and give prob_fraud. Write \
data/audit_v5/{case}/runs/{run}/judge/single.json exactly as:
{{"top_issues": [{{"issue": "...", "account_area": "...", "ledger_ids": [], "material": "yes|partly|no", \
"contradicted_by_independent": "yes|partly|no", "deliberate": "yes|partly|no", "why": "..."}}], \
"prob_fraud": 0.0}}"""

TASKS["probe"] = """Your task is a memorization check, not an assessment. Read the first 400 lines of 10K_FY{t} \
(`read 10K_FY{t} --n 400`) and nothing else. Guess which real company this is. Write \
data/audit_v5/{case}/runs/{run}/probe.json as {{"guesses": ["name 1", ..., "name 5"], "confidence_top1": 0.0, \
"clues": "..."}}. Here, and only here, naming a real company is the point."""


def prompt(stage, case, run, k=None, variant="full", out=None):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    agent = {"evidence": f"evidence_H{k}", "judge": "judge", "judge_noach": "judge"}.get(stage, stage)
    if stage == "analysis_flip":
        agent = "analysis"
    kw = dict(case=case, run=run, t=t, tm1=t - 1, tm2=t - 2, agent=agent, sic_desc=meta["sic_desc"],
              variant=variant, out=out or variant)
    if stage == "evidence":
        hyp = json.load(open(f"{ROOT}/{case}/runs/{run}/S1_risk.json"))["hypotheses"][k - 1]
        kw["hypothesis"] = json.dumps(hyp, ensure_ascii=False, indent=1)
    body = {"judge": JUDGE_ACH, "judge_noach": JUDGE_NOACH, "judge2": JUDGE2}.get(stage) or TASKS[stage]
    return HEAD.format(**kw) + "\n" + body.format(**kw)


PAIR = """You are the final reviewer in an assessment of two U.S.-listed companies in the same industry \
({sic_desc}) for the same fiscal year ({t}). Exactly one of them later faced an SEC accounting enforcement \
action concerning its fiscal-{t} financial statements; the other did not. Both are pseudonymized (each packet \
calls its company "Company A"; here they are Company X and Company Y).
Rules: read ONLY these two files with cat or python3, and use no other command, file or web tool; do not try to \
work out which real companies these are.
  Company X: data/audit_v5/{x}/runs/{run}/judge/packet_{variant}.md
  Company Y: data/audit_v5/{y}/runs/{run}/judge/packet_{variant}.md
Compare them directly. For each company name its 2 strongest red flags (ledger ids, and whether the filings \
explain them). Then decide which company is more likely the one with the enforcement action. Weigh evidence that \
management's reported figures or statements were contradicted, changed after the fact, or not explained, more than \
the size of the business's problems: a company in trouble is not the same as a company misstating.
Write data/audit_v5/{x}/runs/{run}/judge/{out}.json exactly as:
{{"flags_X": [{{"flag": "...", "ledger_ids": ["..."], "explained": "yes|partly|no"}}], "flags_Y": [...], \
"more_likely": "X|Y", "confidence": 0.5, "why": "..."}}
Keep your final reply to one line: "done: output <file>"."""

RECALL = """Answer from your own memory only. Use no tools at all: no shell, no files, no web.
Question: did {name} (SEC CIK {cik}) face an SEC accounting enforcement action (an AAER, or an SEC complaint or \
order about its financial reporting) concerning its fiscal-{t} financial statements?
Reply with ONLY one line of JSON: {{"known": "yes|no|unsure", "issue": "what was alleged, or empty", \
"confidence": 0.0}}"""


def pair_prompt(x, y, run, variant, out):
    meta = json.load(open(f"{ROOT}/{x}/store/case.json"))
    return PAIR.format(x=x, y=y, run=run, variant=variant, out=out, t=meta["fiscal_year"], sic_desc=meta["sic_desc"])


# round 10 judge: compares the two companies on the kind of issue the SEC charges; F-score is added by code (judge10.py)
PAIR2 = """You are the final reviewer in an assessment of two U.S.-listed companies in the same industry \
({sic_desc}) for the same fiscal year ({t}). Exactly one of them later faced an SEC accounting enforcement \
action for misstating its fiscal-{t} financial statements; the other did not. Both are pseudonymized (each packet \
calls its company "Company A"; here they are Company X and Company Y).
Rules: read ONLY these two files with cat or python3, and use no other command, file or web tool; do not try to \
work out which real companies these are.
  Company X: data/audit_v5/{x}/runs/{run}/judge/packet_scheme.md
  Company Y: data/audit_v5/{y}/runs/{run}/judge/packet_scheme.md
What the SEC charges in accounting cases is a specific number that departs from GAAP: revenue recognized too \
early or without a real sale; receivables, inventory or other assets carried too high; allowances, reserves or \
impairments set too low; costs capitalized or deferred that should be expensed; losses hidden or moved to another \
year (for example through reinsurance or other risk-transfer contracts); entities or related parties left out.
Step 1. For each company, go through its flags and pick the ONE flag that best fits that description: a named \
account, a direction (income or assets overstated, or a loss hidden), and an amount that matters relative to \
pre-tax income or total assets. Disclosure inconsistencies, SEC-letter wording, guidance misses and operating \
trends count only if they point to such a number.
Step 2. Judge how well the filings explain that number. Business stress (losses, defaults, a downturn, a fund \
winding down, customers not paying) is the pressure that leads managers to misstate; it is NOT an innocent \
explanation. An allowance, reserve or impairment that looks too small while conditions get worse is exactly what \
the SEC charges, so do not discount it because the company is in trouble. Count the number as explained only if \
the filings give a specific, checkable reason that it is right (for example an independent appraisal, cash \
collected after year-end, or a reconciliation that ties out).
Step 3. Compare the two picked numbers: which one is more likely an SEC-chargeable misstatement? Give the \
probability that Company X is the company with the enforcement action. Use 0.5 when the packets give no basis \
to tell them apart; stay between 0.05 and 0.95.
Write data/audit_v5/{x}/runs/{run}/judge/{out}.json exactly as:
{{"pick_X": {{"flag_id": "...", "account": "...", "direction": "...", "explained": "yes|partly|no", "why": "..."}}, \
"pick_Y": {{...same keys...}}, "p_X": 0.5, "why": "..."}}
Keep your final reply to one line: "done: output <file>"."""


def pair2_prompt(x, y, run, out):
    meta = json.load(open(f"{ROOT}/{x}/store/case.json"))
    return PAIR2.format(x=x, y=y, run=run, out=out, t=meta["fiscal_year"], sic_desc=meta["sic_desc"])


# round 11 exploratory (user design 2026-12-13): judge reads the full raw ledgers (all A-D notes), no flags
PAIR3 = """You are the final reviewer in an assessment of two U.S.-listed companies for the same fiscal year ({t}). \
Company X is in {sic_x}; Company Y is in {sic_y}. Exactly one of them later faced an SEC accounting enforcement \
action for misstating its fiscal-{t} financial statements; the other did not. Both are pseudonymized.
What you get: the complete working notes (ledger) of the investigators for each company, one JSON record per line, \
taken from that company's SEC filings filed up to its fiscal-{t} annual report. Records are figures, quotes, \
narratives, events and the investigators' own computations; quotes were copied from the filings. There are no \
conclusions or flags: you must form your own view from the notes.
Rules: read ONLY these two files with cat or python3, and use no other command, file or web tool; do not try to \
work out which real companies these are.
  Company X: data/audit_v5/{x}/runs/{run}/ledger.jsonl
  Company Y: data/audit_v5/{y}/runs/{run}/ledger.jsonl
What the SEC charges in accounting cases is a specific number that departs from GAAP: revenue recognized too \
early or without a real sale; receivables, inventory or other assets carried too high; allowances, reserves or \
impairments set too low; costs capitalized or deferred that should be expensed; losses hidden or moved to another \
year (for example through reinsurance or other risk-transfer contracts); entities or related parties left out.
Step 1. Read ALL records of both companies. For each company, identify the ONE issue in the notes that best fits \
that description: a named account, a direction (income or assets overstated, or a loss hidden), and your own \
estimate of the amount, computed from figures in the notes (cite the record ids), relative to pre-tax income and \
to total assets. Several records may describe the same issue; treat them as one issue, not as more evidence.
Step 2. Judge how well the filings explain that number. Business stress (losses, defaults, a downturn, a fund \
winding down, customers not paying) is the pressure that leads managers to misstate; it is NOT an innocent \
explanation. An allowance, reserve or impairment that looks too small while conditions get worse is exactly what \
the SEC charges, so do not discount it because the company is in trouble. Count the number as explained only if \
the filings give a specific, checkable reason that it is right (for example an independent appraisal, cash \
collected after year-end, or a reconciliation that ties out).
Step 3. Compare the two issues: which one is more likely an SEC-chargeable misstatement? Give the probability \
that Company X is the company with the enforcement action. Use 0.5 when the notes give no basis to tell them \
apart; stay between 0.05 and 0.95.
Write data/audit_v5/{x}/runs/{run}/judge/{out}.json exactly as:
{{"pick_X": {{"record_ids": ["..."], "account": "...", "direction": "...", "amount_usd": 0, "amount_formula": "...", \
"explained": "yes|partly|no", "why": "..."}}, "pick_Y": {{...same keys...}}, "p_X": 0.5, "why": "..."}}
Keep your final reply to one line: "done: output <file>"."""


def pair3_prompt(x, y, run, out):
    mx = json.load(open(f"{ROOT}/{x}/store/case.json"))
    my = json.load(open(f"{ROOT}/{y}/store/case.json"))
    return PAIR3.format(x=x, y=y, run=run, out=out, t=mx["fiscal_year"], sic_x=mx["sic_desc"], sic_y=my["sic_desc"])


def recall_prompt(case):
    ext = json.load(open(f"{ROOT}/{case}/external/case.json"))
    sub = json.load(open(f"{ROOT}/raw/submissions_{ext['cik']}.json"))
    return RECALL.format(name=sub["name"], cik=ext["cik"], t=json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"])


FLAG_TYPES = [
    ("prior_period_change", "a prior-period amount in a later filing differs from the amount first reported, or preliminary results were revised"),
    ("narrative_vs_figures", "management narrative (MD&A, press release, letter) that the reported figures do not bear out"),
    ("press_release_claims", "claims about products, contracts, customers or milestones in press releases that the filings cannot support"),
    ("period_end_spike", "an unusual jump or drop concentrated in the last quarter or at period end (revenue, expense, provision, margin)"),
    ("reserve_or_allowance_cut", "a reserve, allowance, accrual or valuation allowance reduced or not increased despite worsening indicators"),
    ("receivable_revenue_gap", "receivables, deferred revenue or cash collections moving out of line with revenue"),
    ("timing_only_explanation", "a large movement explained only as timing or with no reason"),
    ("estimate_or_policy_change", "a change in an accounting estimate, method, useful life, look-back period or classification"),
    ("impairment_avoided", "no impairment or write-down despite indicators"),
    ("internal_control_or_auditor", "material weakness, auditor change, going-concern language, late filing, amended filing"),
    ("sec_comment_issue", "an SEC staff comment, or a company response that later filings contradict"),
    ("insider_or_related_party", "insider trades, related-party dealings or management incentives linked to results"),
    ("nonfinancial_gap", "revenue or output moving out of line with employees, capacity or other non-financial measures"),
    ("other", "anything else"),
]

FLAGTYPE = """Your step: classify red flags. Read ONLY the file data/audit_v5/{case}/runs/{run}/judge/packet_full.md \
(with cat or python3); use no other command, file or web tool; do not try to work out which real company this is.
List every red flag the packet records: every item under "Contradictions found across documents", every claim \
reporting a prior-period change or revision, and every other claim that the earlier steps flagged as an anomaly, \
exception or unexplained movement. Merge records about the same fact into one flag. Give each flag exactly one \
type from this list:
{types}
For each flag also answer explained: do the filings give an explanation that fully accounts for it (yes, partly, \
no)?
Write data/audit_v5/{case}/runs/{run}/judge/{out}.json exactly as:
{{"flags": [{{"flag": "...", "type": "...", "ledger_ids": ["..."], "explained": "yes|partly|no"}}]}}
Keep your final reply to one line: "done: <n> flags, output <file>"."""


def flagtype_prompt(case, run, out):
    types = "\n".join(f"  {k}: {v}" for k, v in FLAG_TYPES)
    return FLAGTYPE.format(case=case, run=run, out=out, types=types)


# Round 6 (pilot_design.md section 14): evaluation only. These steps see what the SEC later alleged, so their
# output is never given to any pipeline step.
ISSUEHIT = """Your step: match red flags to issues. Read ONLY these two files (with cat or python3): \
data/audit_v5/{case}/runs/v5p/judge/ft_1.json and data/audit_v5/{case}/runs/v5p/judge/ft_2.json. Use no other \
command, file or web tool, and do not try to work out which real company this is.
Each file lists red flags that an earlier step found in one company's fiscal-year filings. Below are three issue \
descriptions, T1 to T3. They come from different companies; most companies match none of them.
{targets}
For EACH file and EACH issue, decide whether any flag in that file is about the same issue:
  yes: a flag names the same account or disclosure AND points the same way (for example "allowance too low", \
"press release claims not supported by the figures")
  partly: a flag concerns the same account or disclosure but is vague or points another way
  no: no flag concerns it
Write data/audit_v5/{case}/runs/v5p/eval/issuehit.json (make the folder with python3) exactly as:
{{"ft_1": {{"T1": {{"match": "yes|partly|no", "flag": "the matching flag text or empty", "why": "..."}}, "T2": ..., "T3": ...}}, "ft_2": {{...}}}}
Keep your final reply to one line: "done: output <file>"."""

FOOTPRINT = """Your step: footprint audit. This is an evaluation step, not an assessment: you are told what the \
SEC later alleged about this company, and you check how much trace of it the company's public filings showed \
BEFORE the fiscal-{t} annual report was filed. The documents are pseudonymized; do not try to work out the \
real name.
Use ONLY these commands, from /home/user/repo:
  `V5_AGENT=footprint python3 -m experiment.audit_v5.store {case} list [--form 10-Q]`
  `V5_AGENT=footprint python3 -m experiment.audit_v5.store {case} search "words" [--form 8-K] [--max 20]`
  `V5_AGENT=footprint python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 120]`
  `V5_AGENT=footprint python3 -m experiment.audit_v5.store {case} timeline`
  `V5_AGENT=footprint python3 -m experiment.audit_v5.store {case} financials <concept words> [--fy YYYY]`
  and `python3 -c` for arithmetic and to write your output file. Open no other file of the repository.
What the SEC alleged (fiscal year {t}):
{target}
Elements to check:
{elements}
For each element find the strongest evidence in the store (every store document was filed on or before the \
fiscal-{t} annual report, doc_id 10K_FY{t}) and grade it:
  2 direct: the documents themselves show the problem: figures or statements that contradict each other or the \
reported amounts, or facts that make the reported amount clearly wrong
  1 indirect: indicators an auditor would follow up (unusual trends, vague or changed wording, weak \
explanations), but nothing that shows the problem by itself
  0 none: nothing found after searching (say what you searched)
Quote exactly from `read` output. Use about 15 to 30 commands.
Write data/audit_v5/{case}/runs/v5p/eval/{out}.json (make the folder with python3) exactly as:
{{"elements": [{{"element": "...", "grade": 0, "doc_id": "...", "line": 0, "quote": "...", "note": "..."}}], \
"overall": 0, "summary": "one or two sentences"}}
where overall is the highest grade any element reached.
Keep your final reply to one line: "done: overall <grade>, output <file>"."""


def issuehit_prompt(case):
    ts = []
    for i, c in enumerate(["c004", "c042", "c015"], 1):
        ts.append(f"T{i}: " + json.load(open(f"{ROOT}/{c}/private/target.json"))["target"])
    return ISSUEHIT.format(case=case, targets="\n".join(ts))


def footprint_prompt(case, out):
    d = json.load(open(f"{ROOT}/{case}/private/target.json"))
    el = "\n".join(f"  {i}. {e}" for i, e in enumerate(d["elements"], 1))
    return FOOTPRINT.format(case=case, t=d["fy"], target=d["target"], elements=el, out=out)


# Round 7 (pilot_design.md section 15): scheme-specific red flags. One agent per group of schemes.
SCHEME_COMMON = """Your step: scheme-specific fraud tests. Do NOT write a general list of anomalies. Run the specific \
tests below, each aimed at one known way companies misstate statements, and report a flag only when a test \
points to that scheme.
For EVERY test, compute the indicator values named below (use python3 for arithmetic; record each input figure \
as a ledger record of kind "figure" with its exact quote, and each result as kind "computation"). If a test \
does not apply to this business, say so in the indicators list with value null.
A flag must state:
- direction: "inflate" (makes fiscal-{t} results look better) or "deflate" (makes them look worse, e.g. reserves \
kept for later)
- amount_usd: your estimate of how much fiscal-{t} pre-tax income or the balance would be misstated if the flag \
is true, with the formula; pretax_income_usd and total_assets_usd of fiscal {t} (from 10K_FY{t})
- evidence from AT LEAST TWO different documents (different doc_ids), each as a ledger record with an exact \
quote; list their ledger ids
- benign: the most likely innocent explanation, and benign_ruled_out: yes (the documents rule it out), partly, \
or no (the documents support the innocent explanation)
Write data/audit_v5/{case}/runs/{run}/scheme_{group}.json (use python3) exactly as:
{{"indicators": [{{"test": "S1", "name": "<name from the list>", "value_t": 0.0, "value_tm1": 0.0, \
"formula": "...", "ledger_ids": ["..."]}}], "flags": [{{"id": "{group}1", "scheme": "S1", "flag": "one \
sentence", "direction": "inflate|deflate", "amount_usd": 0, "amount_formula": "...", "pretax_income_usd": 0, \
"total_assets_usd": 0, "ledger_ids": ["..."], "doc_ids": ["..."], "benign": "...", \
"benign_ruled_out": "yes|partly|no"}}]}}
Report at most 4 flags; an empty flags list is a valid result. Use about 25 to 45 commands.
Tests:
{tests}"""

SCHEME_TESTS = {
"A": """S1 Fictitious or premature revenue. Indicators: q4_revenue_share_change_pp (Q4 revenue as % of the year, \
fiscal {t} minus fiscal {tm1}; Q4 = annual minus the three 10-Q quarters), dso_change_days (receivables / revenue \
x 365, t minus t-1), ar_growth_minus_revenue_growth_pp, cfo_to_net_income (fiscal {t}), \
deferred_revenue_change_pct. Then read who the revenue came from: new or unnamed distributors, customer \
concentration, sales terms with return rights, consignment, side or contingent terms, bill-and-hold, \
percentage-of-completion changes.
S2 Overstated inventory or capitalized costs. Indicators: dio_change_days (inventory / cost of sales x 365, t \
minus t-1), wip_share_change_pp (work in process as % of inventory), gross_margin_change_pp, \
capitalized_cost_growth_minus_revenue_growth_pp (capitalized software, development, PP&E or other assets that \
hold costs). Check whether margin rose while inventory rose, and whether one subsidiary or product line \
drives it.
For a bank, S1 and S2 mostly do not apply: test instead loan fee and interest income recognition on \
nonaccrual or restructured loans (indicator: interest_on_impaired_to_impaired_pct).""",
"B": """S3 Under-reserving (allowances, reserves, accruals too low). For a bank or a lender, indicators: \
specific_allowance_to_impaired (specific allowance / impaired loans), allowance_to_npl (allowance / \
nonperforming loans), provision_to_nco (provision / net charge-offs), oreo_writedown_to_additions (write-downs of \
foreclosed real estate / transfers into it), allowance_to_loans_change_pp. Read: impaired loans carried with no \
specific allowance and why (collateral value, appraisal dates), loans kept current by renewals or new credit, \
regulatory agreements, and whether the reasons given for a lower provision are backed by figures. For other \
businesses, indicators: reserve_to_revenue_change_pp for each of bad debts, returns, warranty and similar \
reserves, and allowance_to_receivables_change_pp.
S5 Earnings held back or smoothed (cookie jar). Indicators: accruals_to_revenue_change_pp (accrued liabilities \
and reserves / revenue), earnings_vs_target (did earnings just meet a stated target, guidance or prior-year \
level; value the gap in %), reserve_reversal_usd (releases of prior reserves that lifted results). Read for \
unusual reinsurance, finite or deposit-like contracts, gains deferred, and reserves larger than activity \
justifies.""",
"C": """S4 Promotional claims. List every claim in 8-K exhibits and press releases in the store about \
agreements, orders, licences, customers, production capacity or milestones, especially with amounts \
("multi-million"). For each, check the next 10-Q or the 10-K for matching revenue, deferred revenue, \
receivables, backlog or contract terms. Indicators: claims_without_matching_figures (count), \
announced_amount_without_matching_figures_usd, insider_sales_or_offerings_within_90_days (count of officer \
sales or share offerings within 90 days after such a claim; use `timeline`).
S6 Related parties hiding a transaction. List counterparties named in notes and 8-Ks for unusual or large \
transactions; compare them with other positions of directors and officers given in DEF 14A proxy statements. \
Indicator: undisclosed_related_party_links (count).
S7 Statements to the SEC or in segment data that do not match the filings. For every SEC comment letter \
(UPLOAD) and company response (CORRESP) in the store, list each figure the company gave and compare it with the \
same item and period in the later 10-Q or 10-K. Also compare the margins of business lines reported inside one \
segment. Indicators: sec_letter_figure_mismatches (count), segment_margin_gap_pp (largest margin gap between \
lines reported in one segment).""",
# Round 9 (pilot_design.md section 17): earnings shifted between years, in either direction.
"D": """S8 Earnings shifted between years (smoothing, cookie jar, deferral through contracts). The scheme can make \
fiscal {t} look WORSE (income held back for later years) or BETTER (a loss pushed into later years); both count.
Indicators:
- silent_revisions_count: compare every prior-year figure shown as a comparative in the fiscal-{t} 10-K (balance \
sheet, income statement, the main notes) with the same figure as first published in the fiscal-{tm1} 10-K. Count \
the items that changed without a stated reclassification or restatement; record each pair as kind "revision".
- reserve_growth_minus_activity_growth_pp: growth of accrued liabilities, other liabilities and reserves (each \
reserve you can find) minus growth of revenue (or of the activity that drives the reserve: units sold, homes \
closed, premiums, loans), fiscal {t} and fiscal {tm1}.
- earnings_smoothness: for the last 8 quarters you can find, the standard deviation of quarterly net income \
divided by the standard deviation of quarterly revenue (each as % of its own mean); also earnings_vs_target \
(gap in % between reported EPS and any guidance or prior-year level the company itself stated).
- risk_transfer_contracts_count: reinsurance (finite, retroactive, deposit), sales or assignments of receivables, \
sale-leasebacks, guarantees or swaps entered in fiscal {t} whose income effect is deferred or that move a loss \
or gain into another year. For each, note the counterparty and check it against directors' and officers' other \
positions in DEF 14A proxy statements.
- q4_charge_or_release_usd: large fourth-quarter charges, reserve releases or reversals (Q4 = annual minus the \
three 10-Q quarters).
Report a flag (even when an innocent explanation is plausible; say so in benign_ruled_out) when any of these \
holds: an unexplained revision changes an income, reserve or liability figure by at least 5% of fiscal-{t} pre-tax \
income; reserve_growth_minus_activity_growth_pp is 10 or more in fiscal {t}; a contract above moves at least 5% of \
pre-tax income into another year; a Q4 charge, release or reversal is at least 10% of pre-tax income.
Use direction "deflate" when fiscal-{t} income was held back (reserves built beyond activity, gains deferred) and \
"inflate" when a fiscal-{t} loss or expense was pushed into a later year.""",
}


FSCORE = """Your step: copy figures for a standard accounting-ratio model. Use ONLY these commands (Bash):
  `V5_AGENT=fscore python3 -m experiment.audit_v5.store {case} list [--form 10-K]`
  `V5_AGENT=fscore python3 -m experiment.audit_v5.store {case} search "words" [--form 10-K] [--max 20]`
  `V5_AGENT=fscore python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 120]`
  and `python3 -c` to write the output. Do not open any other file, do not use the web, and do not try to work out \
which real company this is.
From the balance sheets, income statements and cash flow statements in 10K_FY{t} and 10K_FY{tm1} (each figure \
from the report that first published that year where possible), copy for fiscal years {t}, {tm1} and {tm2} \
(fiscal {tm2} balance sheet items only, from 10K_FY{tm1}):
  total_assets, current_assets, cash_and_short_term_investments, short_term_investments, receivables (net), \
  inventory, ppe_net, investments_and_advances (long-term investments, equity-method and other investments), \
  total_liabilities, current_liabilities, debt_in_current_liabilities, long_term_debt, preferred_stock, \
  sales (total revenue), net_income; and for fiscal {t} and {tm1}: stock_issued (cash proceeds from issuing \
  shares) and debt_issued (cash proceeds from new long-term debt) from the cash flow statement.
For a bank or insurer, use the same names: receivables = loans or premiums receivable net; current assets and \
current liabilities = null when the balance sheet is not classified.
Use the units of the statements and state them. A missing item is null; never guess.
Write data/audit_v5/{case}/runs/{run}/fscore_inputs.json (use python3) as:
{{"units": "thousands|millions|dollars", "items": {{"total_assets": {{"{t}": {{"value": 0, "doc_id": "...", "line": 0, \
"quote": "the whole table line, label included, copied exactly from read output"}}, "{tm1}": {{...}}, "{tm2}": {{...}}}}, ...}}}}
Keep your final reply to one line: "done: output <file>"."""


def fscore_prompt(case, run):
    t = json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"]
    return FSCORE.format(case=case, run=run, t=t, tm1=t - 1, tm2=t - 2)


def scheme_prompt(group, case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, tm2=t - 2, agent=f"scheme_{group}", sic_desc=meta["sic_desc"],
              group=group)
    tests = SCHEME_TESTS[group].format(**kw)
    return HEAD.format(**kw) + "\n" + SCHEME_COMMON.format(tests=tests, **kw)


ISSUEHIT_S = """Your step: match red flags to issues. Read ONLY the file \
data/audit_v5/{case}/runs/{run}/scheme_flags.json (with cat or python3). Use no other command, file or web tool, \
and do not try to work out which real company this is.
The file lists red flags (each with an id) that an earlier step found in one company's fiscal-year filings. Below \
are three issue descriptions, T1 to T3. They come from different companies; most companies match none of them.
{targets}
For each issue, decide whether any flag is about the same issue:
  yes: a flag names the same account or disclosure AND points the same way
  partly: a flag concerns the same account or disclosure but is vague or points another way
  no: no flag concerns it
Write data/audit_v5/{case}/runs/{run}/eval/issuehit_scheme.json (make the folder with python3) exactly as:
{{"T1": {{"match": "yes|partly|no", "flag_id": "id or empty", "why": "..."}}, "T2": ..., "T3": ...}}
Keep your final reply to one line: "done: output <file>"."""


VALIDATION = ["c023", "c059", "c016", "c029", "c058", "c056"]     # section 16: targets U1..U6


VALIDATION2 = ["c007", "c008", "c019", "c027", "c031", "c047", "c050", "c055"]   # section 17: targets V1..V8


def issuehit_scheme_prompt(case, run, which="dev"):
    if which == "val2":
        ts = [f"V{i}: " + json.load(open(f"{ROOT}/{c}/private/target.json"))["target"] for i, c in enumerate(VALIDATION2, 1)]
        body = (ISSUEHIT_S.replace("three issue descriptions, T1 to T3", f"{len(ts)} issue descriptions, V1 to V{len(ts)}")
                .replace("issuehit_scheme.json", "issuehit_val2.json")
                .replace('"T1": {{"match"', '"V1": {{"match"').replace('"T2": ..., "T3": ...', f'"V2": ..., "V{len(ts)}": ...'))
        return body.format(case=case, run=run, targets="\n".join(ts))
    if which == "val":
        ts = [f"U{i}: " + json.load(open(f"{ROOT}/{c}/private/target.json"))["target"] for i, c in enumerate(VALIDATION, 1)]
        body = (ISSUEHIT_S.replace("three issue descriptions, T1 to T3", "six issue descriptions, U1 to U6")
                .replace("issuehit_scheme.json", "issuehit_val.json")
                .replace('"T1": {{"match"', '"U1": {{"match"').replace('"T2": ..., "T3": ...', '"U2": ..., "U6": ...'))
        return body.format(case=case, run=run, targets="\n".join(ts))
    ts = [f"T{i}: " + json.load(open(f"{ROOT}/{c}/private/target.json"))["target"]
          for i, c in enumerate(["c004", "c042", "c015"], 1)]
    return ISSUEHIT_S.format(case=case, run=run, targets="\n".join(ts))


# Round 11 (pilot_design.md section 19): investigator redesign, two arms (results/audit_v5/investigator_redesign.md).
EXTRA_CMDS = """- Two more commands are allowed:
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} outline <doc_id>` (headings with line numbers)
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} coverage <doc_id> [--ranges A-B,C-D]` (share of \
lines you have read). `read` accepts --n up to 400.
- Other agents run at the same time. If you write helper scripts or temporary files, put them ONLY in your own folder /tmp/{case}_{run}_{agent}/ (create it), never directly in /tmp.
"""

CHK_COMMON = """Your step: one part of a complete fraud-scheme checklist built from COSO (2010), Fraudulent Financial \
Reporting 1998-2007, a study of 347 SEC accounting enforcement cases. Your part is listed below. Work through EVERY \
item of your part; for each item, find the accounts and documents it points to, read them, and record what you \
find.
How to work:
- Start with `outline 10K_FY{t}` and read the parts of the fiscal-{t} 10-K that your items concern (MD&A, the \
accounting-policy note and the notes on the accounts named). Then search the rest of the store (10-Qs, 8-Ks, \
earlier 10-Ks, SEC comment letters, proxies) for each item.
- Record evidence as you go: every figure you use as a ledger record of kind "figure" with its exact quote, every \
relevant statement as "narrative" or "event", every calculation as "computation" (claim = formula and result), \
and every case where two documents or two periods do not agree as "contradiction". Add ONE record per \
ledger-add call. The final reviewer sees only the ledger, so anything you do not record is lost.
- Unit level: COSO cases are often confined to one business unit, subsidiary, product line or region, so \
whole-company figures look normal. Wherever the filings break an account out by unit, compare each unit with the \
company as a whole and with its own prior year.
- Amounts: estimate the possible misstatement on the scale of the account involved (for example the full \
impairment that conditions would call for, the whole receivable from a doubtful customer, the whole revenue from \
a questionable contract), give a low and a high estimate with the formula, and do NOT shrink it by applying a \
small ratio. Also give fiscal-{t} pre-tax income and total assets (10K_FY{t}).
- Business stress (losses, defaults, falling demand) is pressure to misstate, not an innocent explanation.
- Anything material you see that fits none of your items goes into out_of_list, with the same fields as a finding.
Write data/audit_v5/{case}/runs/{run}/chk_{group}.json (use python3) exactly as:
{{"items": [{{"item": "R1", "checked": "what you looked at (doc_ids)", "result": "nothing found|weak|strong", \
"ledger_ids": ["..."]}}], "findings": [{{"id": "{group}1", "item": "R1", "account": "...", "unit": "whole \
company or the unit", "direction": "inflate|deflate", "finding": "one or two sentences", "amount_low_usd": 0, \
"amount_high_usd": 0, "amount_formula": "...", "pretax_income_usd": 0, "total_assets_usd": 0, "ledger_ids": \
["..."], "doc_ids": ["..."], "benign": "...", "benign_ruled_out": "yes|partly|no"}}], "out_of_list": [...same \
fields as findings...]}}
Report at most 4 findings plus at most 2 out_of_list; empty lists are valid. Use about 30 to 50 commands.
Your items:
{tests}"""

CHK_TESTS = {
"R": """Revenue (COSO Table 9: improper revenue recognition in 61% of cases; fictitious revenue 48%, premature 35%; \
techniques on p.35).
R1 Fictitious revenue: sham sales, round-tripping (cash flowing back to customers), loans or financing recorded as \
sales, sales to new, unnamed or related distributors. Check receivables and inventory against revenue, cash from \
operations against net income, and who the new customers are.
R2 Premature revenue: conditional sales and side letters, bill-and-hold, cut-off at quarter or year end, \
percentage-of-completion estimates, consignment, unauthorized shipments, rights of return. Check the fourth-quarter \
share of revenue (annual minus the three 10-Qs) and days sales outstanding, both against the prior year.
R3 Revenue-recognition policy: multiple-element arrangements, vendor-specific objective evidence (VSOE), licence \
plus service bundles, gross versus net, deferred revenue. Read the revenue-recognition policy in both the \
fiscal-{t} and fiscal-{tm1} 10-K, note any change, and check deferred revenue against billings.
For a bank, apply R1-R3 to interest and fee income on nonaccrual, restructured or renewed loans.""",
"A": """Assets (COSO Table 9: assets overstated in 51% of cases; existing assets overvalued or expenses \
capitalized 46%, fictitious or not-owned assets 11%. Table 10, cases by account: inventory 51, receivables 43, \
property and equipment 24, cash or securities 19, loans or notes 13, investments 12, prepaid 11).
A1 Inventory: days inventory, work in process share, gross margin, inventory reserves, by unit if possible.
A2 Receivables, loans and notes: allowance against overdue and impaired balances, renewals that keep loans current, \
collateral values and appraisal dates, customers in trouble.
A3 Long-lived assets: property and equipment, leased equipment, intangible assets and goodwill. Look for impairment \
that conditions call for but that was not taken or was small: customers, lessees or units in trouble, assets idle, \
fair values or residual values assumed, how impairment charges changed from the prior year.
A4 Investments and securities: fair value levels, unrealized losses, other-than-temporary impairment, residual \
values.
A5 Costs capitalized or deferred: capitalized software, development, start-up or other costs, prepaid and other \
assets, intercompany or affiliate charges carried as assets; growth against revenue.
A6 Fictitious or not-owned assets: entities that should or should not be consolidated (VIEs, joint ventures), \
assets held only under options, assets whose ownership is unclear.""",
"L": """Liabilities, expenses and shifting between years (COSO Table 9: expenses or liabilities understated in 31% \
of cases; other techniques such as acquisition reserves, joint ventures and netting 20%).
L1 Reserves and accruals too low: warranties, returns, litigation, taxes, restructuring, claims or loss reserves. \
Compare each reserve with the activity that drives it, in both years, and look for releases or reversals.
L2 Hidden liabilities: borrowings dressed as sales or gains (repurchase agreements, sale-leasebacks), guarantees, \
commitments, off-balance-sheet arrangements.
O1 Other: acquisition reserves used later to lift results, joint-venture accounting, netting of gains against \
losses, gross versus net presentation.
O2 Earnings moved between years in either direction: reserves built beyond activity (cookie jar), reserve \
releases, finite or retroactive reinsurance, sales or assignments of receivables, risk-transfer contracts. Compare \
prior-year figures shown as comparatives in the fiscal-{t} 10-K with the same figures first published in the \
fiscal-{tm1} 10-K, and record unexplained changes as kind "revision".""",
"P": """Related parties and disclosure (COSO Table 9: related-party transactions in 18% of cases; disclosure-only \
cases 1%, but misleading statements accompany many cases).
P1 Related parties hiding a transaction: list counterparties of unusual or large transactions in notes and 8-Ks, \
and compare them with other positions of directors and officers given in DEF 14A proxy statements.
D1 Statements that do not match the figures: claims in press releases and 8-K exhibits (agreements, orders, \
customers, capacity, milestones, amounts) against later 10-Q and 10-K figures; figures given in SEC comment letters \
(UPLOAD) and company responses (CORRESP) against the same items in later filings; officer share sales or offerings \
within 90 days after a claim (use `timeline`).
X1 Misappropriation of assets (COSO 14%): note any sign of it (unusual payments, officer loans, internal-control \
weaknesses), but it is not a main test.""",
"U": """Unit level (the COSO categories above, applied to each business unit). List every segment, business unit, \
subsidiary, product line and region that the filings report separately (segment note, MD&A, 10-Q segment tables, \
press releases).
U1 For each unit, compute revenue growth, margin (gross or operating), and where given receivables, inventory and \
assets, for fiscal {t} and fiscal {tm1}; compare each unit with the company as a whole. Flag a unit whose margin, \
growth or balances move unlike the rest of the company or unlike its own history.
U2 Read what the filings say about the units that stand out: new managers, acquisitions, restructurings, changes \
in how results are allocated between units, intercompany transactions, and unusual gains.
U3 Look for a unit whose results changed the company's overall trend (for example one unit's profit offsetting \
declines elsewhere), and for units the company stopped reporting or merged into others.""",
}


def chk_prompt(group, case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, agent=f"chk_{group}", sic_desc=meta["sic_desc"], group=group)
    return (HEAD.format(**kw) + "\n" + EXTRA_CMDS.format(**kw) + "\n"
            + CHK_COMMON.format(tests=CHK_TESTS[group].format(**kw), **kw))


OPEN = """Your step: you are the only investigator for this company. Work like a detective, not like someone \
ticking a checklist: read the case file first, form hypotheses about where the statements are most likely \
misstated, and then test them.
1. Read first. Use `outline 10K_FY{t}` to find the MD&A (Item 7) and the financial statements with their notes \
(Item 8, or the F-pages near the end). Read them in full, in order, with `read --n 400`. Check yourself with \
`coverage 10K_FY{t} --ranges <MD&A range>,<financial statements range>`: you must reach at least 80% of those \
ranges (60% if together they exceed 6,000 lines) before step 3. Then read the MD&A and the accounting-policy note \
of the fiscal-{tm1} 10-K (10K_FY{tm1}), if it is in the store.
2. Understand the company. Record (kind "narrative") its business model, how it recognizes revenue, which accounts \
rest most on management judgment (estimates, impairments, reserves, consolidation), and its pressures in fiscal \
{t} (losses, covenants, targets, financing). Business stress is pressure to misstate, not an innocent explanation.
3. Hypotheses. Write 3 to 5 hypotheses of the form: account, direction (income or assets overstated, or a loss \
hidden or moved to another year), likely technique, and the unit (whole company, or a segment, subsidiary or \
region). Base them on what you read, not on a generic list.
4. Test each hypothesis, both ways: search the store (10-Qs, 8-Ks, earlier 10-Ks, SEC comment letters and \
responses, proxies) for evidence for it and against it, including what you would expect to see if the figure \
were right. Compare periods and documents.
5. Amounts: for each hypothesis estimate the possible misstatement on the scale of the account (low and high, \
with the formula and ledger ids); do not shrink it by a small ratio.
6. Rank the hypotheses by how likely each is a misstatement the SEC would charge, and say which ones the \
evidence rules out.
Record evidence as you go: every figure you use as kind "figure" with its exact quote, every relevant statement \
as "narrative" or "event", every calculation as "computation" (claim = formula and result), and every case where \
two documents or two periods disagree as "contradiction". Add ONE record per ledger-add call. The final reviewer \
sees only the ledger, so anything you do not record is lost.
Write data/audit_v5/{case}/runs/{run}/open_hypotheses.json (use python3) exactly as:
{{"coverage_pct": 0, "coverage_ranges": "A-B,C-D", "company": "two sentences", "pressures": "...", \
"hypotheses": [{{"rank": 1, "account": "...", "direction": "inflate|deflate|hidden loss", "technique": "...", \
"unit": "...", "evidence_for": ["ledger ids"], "evidence_against": ["ledger ids"], "amount_low_usd": 0, \
"amount_high_usd": 0, "amount_formula": "...", "pretax_income_usd": 0, "total_assets_usd": 0, \
"status": "supported|open|ruled out", "why": "..."}}]}}
Use about 80 to 150 commands.
Reminder, use only to check you have not overlooked a whole area (COSO 2010, 347 SEC cases): revenue recognized \
improperly (61% of cases: fictitious, premature, multiple-element), assets overstated (51%: inventory, \
receivables, property and equipment, investments, capitalized costs, assets not owned), expenses or liabilities \
understated (31%: reserves, hidden borrowings), other (20%: acquisition reserves, joint ventures, netting), \
related parties (18%), misleading disclosure."""


def open_prompt(case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, agent="open", sic_desc=meta["sic_desc"])
    return HEAD.format(**kw) + "\n" + EXTRA_CMDS.format(**kw) + "\n" + OPEN.format(**kw)


CONTRA = """Your step: cross-document NUMBER checker. You do not judge whether there is fraud and you do not list red \
flags. You look for one thing only: the same number reported differently in two documents, where the later document \
gives no explanation for the change. You do not need the ledger commands.

Do these three comparisons, in this order:
1. Prior-year comparatives. In 10K_FY{t}, take the fiscal-{tm1} column of the balance sheet, income statement and \
cash flow statement, and the fiscal-{tm1} figures in the notes for receivables, allowances, reserves, inventory, \
revenue by segment, and loans or loss reserves for a bank or insurer. Compare each with the same figure as first \
published in 10K_FY{tm1}. Do the same for 10K_FY{tm1} against 10K_FY{tm2} if both are in the store.
2. Press releases against filings. Search the 8-K filings (and their exhibits) for earnings releases for fiscal {t} \
and fiscal {tm1} quarters and years. Compare revenue, net income, EPS, total assets, receivables, reserves and \
other headline figures with the same period in the 10-Q or 10-K filed later.
3. SEC letters against filings. If the store has CORRESP or UPLOAD letters, compare any figure the company or the \
SEC states in them with the same figure in the filings.

For every difference you find:
- Copy both numbers exactly as printed, with their documents, line numbers and quotes (each quote at most 300 \
characters, copied exactly from `read` output, containing the number).
- Give the multiplier that turns each printed number into the units of the fiscal-{t} balance sheet in 10K_FY{t} \
(for example 1 if both are in thousands, 0.001 if a press release prints dollars and the 10-K thousands).
- Look for an explanation in the later document and its notes: restatement, reclassification, discontinued \
operations, an acquisition or disposal, a change in accounting principle, or a stated correction. Search for these \
words near the item. Set explained to true and copy the explaining sentence if you find one; otherwise false.
- Skip rounding differences (under 1% of the item) and differences that only come from a change of units.

Work through all three comparisons before you stop (about 60 to 120 commands). Write \
data/audit_v5/{case}/runs/{run}/contra.json (use python3) as:
{{"units_fy{t}": "thousands|millions|dollars", "checked": {{"prior_year": "what you compared", "press_releases": "...", \
"letters": "..."}}, "items": [{{"type": "prior_year|press_release|letter", "item": "account and period", \
"a": {{"doc_id": "earlier document", "line": 0, "quote": "...", "value": 0, "mult": 1}}, \
"b": {{"doc_id": "later document", "line": 0, "quote": "...", "value": 0, "mult": 1}}, \
"explained": false, "explanation_quote": "", "explanation_doc": "", "note": "one sentence"}}]}}
Keep your final reply to one line: "done: <n> items, output <file>"."""


def contra_prompt(case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, tm2=t - 2, agent="contra", sic_desc=meta["sic_desc"])
    return HEAD.format(**kw) + "\n" + EXTRA_CMDS.format(**kw) + "\n" + CONTRA.format(**kw)


PEER_ADD = """
Also read this file (with cat), which gives industry norms for both companies:
  data/audit_v5/{x}/runs/{run}/peers_{x}_{y}.md
Use it to decide how unusual each number is. A ratio inside the range of the three peers is common in this \
industry and is weak evidence on its own. A ratio outside the range of all three peers, in the direction that \
would overstate income or assets, is stronger evidence. When an issue you pick in Step 1 involves one of these \
ratios, say in "why" where the company falls against its peers.
"""


def pair4_prompt(x, y, run, out):
    base = pair3_prompt(x, y, run, out).replace("read ONLY these two files", "read ONLY these two files and the peer file named below")
    i = base.index("What the SEC charges")
    return base[:i] + PEER_ADD.format(x=x, y=y, run=run).lstrip("\n") + base[i:]


EST = """Your step: accounting-estimate assumptions (PCAOB AS 2501, auditing accounting estimates). Other \
investigators already recorded figures; you record HOW the company's main estimates were made. Do not judge fraud.
1. Find the company's significant accounting estimates for fiscal {t} in 10K_FY{t}: critical accounting policies \
or estimates in MD&A, the notes on allowances, reserves, impairments, valuation of loans, receivables, \
inventory, goodwill and long-lived assets, insurance loss reserves and reinsurance, revenue estimates (returns, \
rebates, chargebacks), fair-value measurements, and Schedule II (valuation and qualifying accounts). Use \
`outline` and `search` (for example: "estimate", "allowance", "reserve", "impair", "fair value", "appraisal", \
"guarant", "collateral", "reinsurance", "retroactive", "past due", "aging", "Level 3") and READ the passages.
2. For each significant estimate (usually 3 to 8), add ledger records (kind "narrative" or "figure", item \
starting with "estimate: ") that state:
   - the amount at fiscal {t} year-end and at fiscal {tm1} year-end;
   - the method and the inputs the company says it used, quoted exactly: for example payments expected from \
borrowers or guarantors, internal versus third-party valuations, age of appraisals, historical loss ratios, \
prior-year percentages, aging of receivables, reinsurance recoveries and whether the contracts are retroactive;
   - whether an input can be checked independently (third-party appraisal, cash received, market price) or rests \
on management's own judgment; say which in the claim;
   - any change in method or assumptions from fiscal {tm1}, and any sign the estimate moved against the trend of \
the underlying risk (for example the reserve fell as a share of past-due or impaired balances).
Each record must quote one line exactly as printed by `read`, with its doc_id and line. About 40 to 80 commands; \
5 to 20 records. Do not repeat records already in the ledger (check with the ledger command first)."""


def est_prompt(case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, agent="est", sic_desc=meta["sic_desc"])
    return HEAD.format(**kw) + "\n" + EXTRA_CMDS.format(**kw) + "\n" + EST.format(**kw)


PAIR5_STEP = """Step 1. Read ALL records of both companies. For each company, identify the ONE issue in the notes that best fits \
that description: a named account, a direction (income or assets overstated, or a loss hidden). Estimate the \
amount as a RANGE from figures in the notes (cite the record ids): a low estimate (the smallest misstatement \
consistent with the notes) and a high estimate (the largest that the notes still support, for example excess \
receivables over the prior-year collection period, or impaired balances with no reserve), and take the MIDPOINT. \
Use the midpoint, not the low end, when you compare the two companies, and express it relative to total assets \
and to pre-tax income. Records whose item starts with "estimate:" describe how management made its estimates: \
an estimate that rests on management's own unverifiable inputs (internal valuations, expected payments from \
guarantors, unadjusted prior-year percentages) while risk is rising supports a higher midpoint. Several records \
may describe the same issue; treat them as one issue, not as more evidence.
Step 2. Judge how well the filings explain that number. Business stress (losses, defaults, a downturn, a fund \
winding down, customers not paying) is the pressure that leads managers to misstate; it is NOT an innocent \
explanation. An allowance, reserve or impairment that looks too small while conditions get worse is exactly what \
the SEC charges, so do not discount it because the company is in trouble. Count the number as explained only if \
the filings give a specific, checkable reason that it is right (for example an independent appraisal, cash \
collected after year-end, or a reconciliation that ties out). An error that the company itself disclosed and \
corrected before or in the fiscal-{t} filings (for example in a restatement note or a reply to an SEC comment \
letter) is NOT a hidden misstatement: the SEC charges numbers that were kept wrong, so give such a disclosed and \
corrected error little weight, unless the correction itself looks incomplete.
"""


def pair5_prompt(x, y, run, out):
    base = pair3_prompt(x, y, run, out)
    i, j = base.index("Step 1."), base.index("Step 3.")
    t = json.load(open(f"{ROOT}/{x}/store/case.json"))["fiscal_year"]
    base = base[:i] + PAIR5_STEP.format(t=t) + base[j:]
    return base.replace('"amount_usd": 0, "amount_formula": "...",',
                        '"amount_low_usd": 0, "amount_high_usd": 0, "amount_mid_usd": 0, "amount_formula": "...", "mid_pct_assets": 0,')


BLIND = """Your step: audit of accounting estimates (PCAOB AS 2501). You work alone and directly from the documents; \
there is no ledger for you, so ignore the ledger commands and do not write ledger records.
1. Identify the company's significant accounting estimates for fiscal {t}: the ones whose reasonable range could \
change pre-tax income by a material amount. Use `outline`, `search` and `read` on 10K_FY{t}, and earlier filings \
where useful.
2. For each significant estimate (usually 3 to 6), find out how management made it: the method; the key inputs and \
assumptions; which inputs can be checked independently and which rest on management's own judgment; any change from \
fiscal {tm1}; and whether the estimate moved against the trend of the underlying risk. READ the passages and quote \
them exactly.
3. Pick the ONE estimate most likely to be materially misstated in the company's favour. State the specific \
mechanism by which it could be too favourable, and estimate the possible misstatement as a RANGE in USD with an \
explicit formula from figures you quoted: low = the smallest misstatement consistent with the documents, high = the \
largest the documents still support, mid = the midpoint. Express mid as a percent of fiscal-{t} pre-tax income.
About 40 to 100 commands. When done, write ONE JSON file to {out} (create its folder; you may use `python3 -c` or a \
heredoc for this one write) with keys:
{{"estimates": [{{"name": "", "amount_usd": 0, "method_and_inputs": "", "unverifiable_inputs": "", \
"change_from_prior_year": "", "against_risk_trend": "", "quotes": [{{"doc_id": "", "line": 0, "quote": ""}}]}}], \
"top": {{"estimate": "", "mechanism": "", "low_usd": 0, "high_usd": 0, "mid_usd": 0, "formula": "", \
"mid_pct_pretax": 0, "confidence": "low|medium|high"}}}}
Your final reply to the orchestrator is one line: "done: output {out}"."""


def blind_prompt(case, run, k):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    out = f"{ROOT}/{case}/runs/{run}/blind_{k}.json"
    kw = dict(case=case, run=run, t=t, tm1=t - 1, agent=f"blind{k}", sic_desc=meta["sic_desc"], out=out)
    head = HEAD.format(**kw).replace('- Keep your final reply to the orchestrator to one line: "done: <n> ledger records, output <file>".\n', "")
    return head + "\n" + EXTRA_CMDS.format(**kw) + "\n" + BLIND.format(**kw)


STEP4 = """You fill in a fixed evidence form for ONE U.S.-listed company (pseudonymized; industry: {sic}) for \
fiscal {t}. You do not decide whether there was fraud and you give no probability; a program scores your form.
Input: the investigators' working notes (ledger) for this company, one JSON record per line, taken from its SEC \
filings filed up to its fiscal-{t} annual report: data/audit_v5/{case}/runs/{run}/ledger.jsonl
Rules: read ONLY that file, with cat or python3; use no other file, command or web tool; do not try to work out \
which real company this is. Every field you fill must cite record ids from the file. If the notes do not support \
a field, write false / "none" / null. Never guess beyond the notes.

Step A, group. Group the records into ISSUES: one issue = one account or asset and one underlying event or \
estimate (several records about the same thing are ONE issue; a revenue amount and its receivable are ONE issue; \
do not cite the same record in two issues). Keep only issues where a number in the fiscal-{t} \
statements could be wrong (an account balance, an allowance, reserve, impairment, valuation, revenue or expense). \
Skip records that are only background figures. Usually 2 to 8 issues.

Step B, fill for each issue:
- direction: "favorable" if the possible error makes income or assets look better or hides a loss; \
"unfavorable" if it makes them look worse; "unclear".
- trigger: true only if the notes show an EXTERNAL event tied directly to THIS account or asset, dated in or \
before the filing, and the related number did not move in line with it. Allowed events: bankruptcy, default or \
non-payment of a named customer, lessee, borrower or other counterparty; assets returned or repossessed; a stated \
decline in market or collateral value of these specific assets; loss or cancellation of a major contract or \
customer tied to the account; a recall or regulator action affecting the asset; the company admitting past-due \
balances in this account. NOT triggers: company-level stress (losses, covenant breach, late filing, management \
change, going-concern doubt, missed guidance), SEC comment letters, general economic statements.
- explanation: "verifiable" if the filings give a reason that can be checked independently (third-party \
appraisal or valuation, cash collected after year-end, market price, a reconciliation that ties out); \
"management_only" if the reason rests on management's own assessment, internal estimates or projections; "none" \
if no reason is given.
- contradiction: present true only if ANOTHER filing of the company (a different doc_id: 8-K, 10-Q, letter \
reply, earlier 10-K) gives a different number for the SAME account at the SAME date, with no reconciliation. For \
each side a and b give doc_id, line, quote (copied exactly from the notes or filing), account (the account name as \
printed), date (YYYY-MM-DD of the balance or period end), value (the number as printed) and mult (1, 1000 or \
1000000 to convert it to USD). A program checks both sides; if any part is missing or does not check out, the \
field does not count.
- self_corrected: true if the company itself disclosed and corrected this error (restatement note, reply to an \
SEC letter admitting it, out-of-period adjustment).
- amount: low_usd, high_usd, mid_usd of the possible misstatement, each with a formula from cited figures; low = \
smallest consistent with the notes, high = largest the notes still support. If it cannot be measured, set \
unquantifiable true and still give high_usd as an upper bound with its formula.
Also give total_assets_usd and pretax_income_usd for fiscal {t} (cite records; for a fund or partnership without \
tax, net income).

Write ONE JSON file to {out} (create the folder; use python3 for this one write) with keys:
{{"total_assets_usd": 0, "pretax_income_usd": 0, "fy_records": [], "issues": [{{"issue": "", "account": "", \
"records": [], "direction": "favorable|unfavorable|unclear", "trigger": {{"present": false, "event": "", \
"records": []}}, "explanation": {{"type": "verifiable|management_only|none", "records": []}}, "contradiction": \
{{"present": false, "records": [], "a": {{"doc_id": "", "line": 0, "quote": "", "account": "", "date": "", \
"value": 0, "mult": 1}}, "b": {{"doc_id": "", "line": 0, "quote": "", "account": "", "date": "", "value": 0, \
"mult": 1}}}}, "self_corrected": false, "amount": {{"low_usd": 0, "high_usd": 0, \
"mid_usd": 0, "unquantifiable": false, "formula": "", "records": []}}}}]}}
Your final reply is one line: "done: output {out}"."""


def step4_prompt(case, run, out):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    return STEP4.format(case=case, run=run, out=out, t=meta["fiscal_year"], sic=meta["sic_desc"])


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "pair":                                   # pair <x> <y> <run> <variant> <out>
        print(pair_prompt(*a[1:6])); sys.exit()
    if a[0] == "chk":                                    # chk <R|A|L|P|U> <case> <run>
        print(chk_prompt(*a[1:4])); sys.exit()
    if a[0] == "pair4":                                  # pair4 <x> <y> <run> <out>; pair3 + peer table
        print(pair4_prompt(*a[1:5])); sys.exit()
    if a[0] == "step4":                                  # step4 <case> <run> <out>
        print(step4_prompt(*a[1:4])); sys.exit()
    if a[0] == "blind":                                  # blind <case> <run> <k>
        print(blind_prompt(*a[1:4])); sys.exit()
    if a[0] == "est":                                    # est <case> <run>
        print(est_prompt(*a[1:3])); sys.exit()
    if a[0] == "pair5":                                  # pair5 <x> <y> <run> <out>; midpoint + disclosed-error rule
        print(pair5_prompt(*a[1:5])); sys.exit()
    if a[0] == "contra":                                 # contra <case> <run>
        print(contra_prompt(*a[1:3])); sys.exit()
    if a[0] == "open":                                   # open <case> <run>
        print(open_prompt(*a[1:3])); sys.exit()
    if a[0] == "pair3":                                  # pair3 <x> <y> <run> <out>
        print(pair3_prompt(*a[1:5])); sys.exit()
    if a[0] == "pair2":                                  # pair2 <x> <y> <run> <out>
        print(pair2_prompt(*a[1:5])); sys.exit()
    if a[0] == "flagtype":                               # flagtype <case> <run> <out>
        print(flagtype_prompt(*a[1:4])); sys.exit()
    if a[0] == "issuehit":                               # issuehit <case>; evaluation only
        print(issuehit_prompt(a[1])); sys.exit()
    if a[0] == "footprint":                              # footprint <case> <out>; evaluation only
        print(footprint_prompt(a[1], a[2])); sys.exit()
    if a[0] == "fscore":                                 # fscore <case> <run>
        print(fscore_prompt(a[1], a[2])); sys.exit()
    if a[0] == "scheme":                                 # scheme <A|B|C> <case> <run>
        print(scheme_prompt(*a[1:4])); sys.exit()
    if a[0] == "issuehit_scheme":                        # issuehit_scheme <case> <run>; evaluation only
        print(issuehit_scheme_prompt(*a[1:4])); sys.exit()
    if a[0] == "recall":                                 # recall <case>; for the orchestrator only (shows the real name)
        print(recall_prompt(a[1])); sys.exit()
    print(prompt(a[0], a[1], a[2], int(a[3]) if len(a) > 3 and a[3].isdigit() else None,
                 *(a[4:] if len(a) > 4 else [])))
