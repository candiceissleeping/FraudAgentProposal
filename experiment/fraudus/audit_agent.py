"""Agent built from the order of the U.S. public-company auditing standards, run as a pipeline controlled by code.

  python -m experiment.fraudus.audit_agent subset            # print the 10 pairs of the first trial
  python -m experiment.fraudus.audit_agent run [--limit N] [--workers 2] [--ids c001,c002]
  python -m experiment.fraudus.audit_agent report

DESIGN (written 2026-12-08, before any run of this arm; reasons in reports/auditor-fraud-procedures.md and
reports/agent-audit-design-draft.md)
  Same 60-case sample, original filings (--source full of pilot.py), same model, same offline settings, same task
  wording and answer format as the other arms. The difference from the minimal agent (agent_5y): the work is split
  into steps that follow the structure of PCAOB AS 2110 (understand the company .07-.17, governance and controls
  .18-.40, analytical procedures .46-.48, fraud brainstorming .52, fraud risk factors .65-.69, revision .74), the
  responses of AS 2401 (.52-.67) and the overall evaluation of AS 2810 (.05-.09, .24-.28). Each step is a separate
  `claude -p` call; code passes the earlier results on, checks every answer and asks once more if a check fails.
    S1 understand   files: 5 reports   company profile, governance and controls as disclosed
    S2 expect       no files           expected relationships, written before any figure is seen (AS 2110.48)
    S3 extract      files: 5 reports   key figures of each year from the report that first published them, and
                                       prior-year figures that a later report changed
    (code)                             ratios and year-to-year changes are computed by this program, not the model
    S4 compare      no files           ratio table against the expectations; list of unexpected results
    S5 brainstorm   files: 5 reports   fraud risk factors with quotes; hypotheses of how fraud could have been
                                       committed and concealed. Must cover revenue (AS 2110.68; or say why
                                       implausible), accounting estimates, unusual or related-party transactions,
                                       and disclosures (AS 2110.67), each with what would be seen if true or false
    S6 test         files: 5 reports   one call per hypothesis (at most 6), with the procedure for its area:
                                       disaggregated revenue analysis (AS 2401.54), retrospective review of
                                       estimates (AS 2401.64, AS 2810.27), significant unusual transactions
                                       (AS 2401.66-.67), missing or vague disclosures (AS 2110.67)
    S7 review       no files           contradictions with the earlier view; asks for at most 2 further tests
                                       (AS 2110.74), which are then run as S6
    S8 evaluate     files: 5 reports   management's explanations of the unexpected results, innocent explanations
                                       (AS 2401.11), weighing, then the probability in the usual answer format
  Not done because public filings do not allow it: inquiries, journal-entry testing, confirmations, observation,
  proxy statements, peer comparison.

FIRST TRIAL: 10 PAIRS (written before any run of this arm)
  Which: 10 of the 30 matched pairs, drawn at random with numpy default_rng(20261208), without looking at any
  result. Leak-flagged pairs are not excluded from the draw.
  Purpose: to see whether the pipeline works, not to decide whether it beats the other arms. 20 cases cannot show
  a difference of the size that matters (on 60 cases the interval of agent_5y minus single_5y was -0.017 to 0.090).
  What will be reported:
    1. Did every step give an answer that passed its check (per step, number of cases).
    2. Cost, time, calls and tool calls per case.
    3. AUC of agent_audit and of single_5y, agent_5y and name_only on the same 20 cases, with pair-bootstrap
       intervals. Descriptive only: no reading of "ahead" or "behind" is made on 10 pairs.
  CHANGE AFTER THE FIRST CASE (2026-12-08, version 2). In c004 (run with version 1) step S8 answered in one turn
  without opening any report, so the instruction to read management's explanations was not followed. At the
  user's request, S8 now must make at least one Grep or Read call (code check, one retry), and its prompt says so.
  Nothing else changed; in particular the generic ratio table, which does not fit banks and insurers, is kept.
  The next case run with version 2: the first fraud case of the 10 pairs, in id order, outside banking and
  insurance (SIC 60-67), chosen so that the unsuitable ratio table does not hide the effect of the change.
  CHANGE AFTER FOUR CASES (2026-12-08, version 3; results go to agent_audit_v3, versions 1-2 stay in agent_audit).
  In c004, c011, c035 and c003 every one of 32 hypothesis tests came back not_supported or cannot_tell and all four
  probabilities were 0.07-0.12, so the fraud and control companies were not separated. Inferred cause: S6 asked
  for evidence "in the reports", which concealed fraud rarely leaves, and the model accepted plausible management
  explanations without corroboration. At the user's request the judgement is changed, and only it:
    S6  no longer gives supported / not_supported / cannot_tell. It rates how much more or less likely the
        findings are if the hypothesis is true than if the statements are honest (five levels, from
        strongly_towards_fraud to strongly_towards_honest), without requiring proof; a management explanation
        removes a finding only if other figures or disclosures corroborate it (AS 2810.08, AS 2401.13); it lists
        the corroboration for each explanation relied on.
    S8  the same corroboration rule; no direct proof required; asked to use the whole range of probabilities.
  Rerun on the same four cases. These four cases (two of them fraud) have now shaped the design twice, so any
  result on them is a development result. Reading for this rerun (descriptive): do the probabilities spread out,
  and does each fraud company get a higher probability than its matched control?
  REMAINING 8 PAIRS WITH VERSION 3 (user's decision, 2026-12-08, written before they were run). Version 3 is
  frozen; no change after this point. The 16 cases of the other 8 pairs have not been used for any design
  decision. Reported, descriptive only (8 pairs cannot establish a difference):
    - for the 8 unused pairs and for all 10 pairs: AUC with pair-bootstrap interval, and in how many pairs the
      fraud company gets the higher probability (ties counted separately), for agent_audit (version 3) and for
      single_5y, agent_5y and name_only on the same cases;
    - spread of the probabilities and the distribution of the S6 assessments;
    - cost and whether every step passed its check.
  Whether to run the other 20 pairs is the user's decision after this trial. If it is run, the reading rule of
  pilot.py applies to the 30 pairs (agent_audit vs single_5y main, agent_audit vs agent_5y second).
"""
import argparse
import concurrent.futures as cf
import json
import os

import numpy as np
import pandas as pd

from ..docfinqa import pilot as dq
from ..edinet import llm
from . import build, pilot

pilot.use_full_reports()
ARM = "agent_audit"
VERSION = 3          # 1: c004 only. 2: S8 must read the reports. 3: graded judgement (see change notes above)
OUT = f"{pilot.OUT}/{ARM}" if VERSION < 3 else f"{pilot.OUT}/{ARM}_v{VERSION}"
SEED = 20261208
N_PAIRS = 10
MAX_TESTS = 6
MAX_FURTHER = 2
ASSESSMENTS = ("strongly_towards_fraud", "towards_fraud", "neutral", "towards_honest", "strongly_towards_honest")
MUST_READ = {"S8"}
DEV_CASES = {"c004", "c035", "c011", "c003"}   # the two pairs that shaped versions 2 and 3   # steps whose answer is rejected if the model made no Grep or Read call

FIELDS = ["revenue", "cost_of_sales", "gross_profit", "sga_expense", "operating_income", "net_income",
          "cash_flow_from_operations", "capital_expenditure", "accounts_receivable", "allowance_for_doubtful_accounts",
          "inventory", "total_current_assets", "total_assets", "total_current_liabilities", "total_debt",
          "shareholders_equity", "deferred_revenue"]

CONTEXT = ("The annual reports (SEC Form 10-K) of a U.S.-listed company for fiscal years {y0} to {t} are files in the "
           "current directory: {files}. Each is long (hundreds of thousands of characters; {marks}), so search and "
           "read selectively with Grep and Read, and run python3 (Bash tool) for any arithmetic. Do not use any "
           "other source.\n\n")
ROLE = ("You are carrying out one step of an assessment of the fiscal-{t} financial statements of this company: how "
        "likely is it that they were materially misstated through fraud, of the kind that later leads the U.S. "
        "Securities and Exchange Commission to bring an accounting enforcement action covering that year? The "
        "assessment follows the way an auditor assesses the risk of material misstatement due to fraud under the "
        "U.S. public-company auditing standards (PCAOB AS 2110 and AS 2401), but it rests only on the company's "
        "annual reports: there are no interviews, journal entries, confirmations or internal documents.\n\n")
NOTES = "Results of the earlier steps:\n<notes>\n{notes}\n</notes>\n\n"
JSON_END = "When you are done, respond with a JSON object in a ```json block with exactly these keys:\n{keys}"

S1 = ("Step: understand the company, and its governance and controls as far as the reports show.\n"
      "Read the business description, management's discussion and analysis, the notes on accounting policies, the "
      "auditor's report, and the sections on legal proceedings, changes in accountants and controls, in all five "
      "reports. Be specific to this company; quote figures or terms where they matter.\n\n")
S1_KEYS = {
    "industry_and_competition": "industry, competitive conditions and how they changed",
    "revenue_sources": "main products or services and how much each contributes",
    "revenue_recognition": "when and how revenue is recognised, and contract terms that affect it",
    "customers_and_suppliers": "key customers and suppliers, concentration",
    "financing_and_covenants": "debt, covenants, recent or planned issues of shares or debt",
    "investments_acquisitions_unconsolidated": "significant investments, acquisitions, unconsolidated entities",
    "judgemental_policies_and_estimates": "list of the accounting policies and estimates that need most judgement",
    "performance_measures_and_targets": "measures management, lenders or analysts focus on; targets tied to "
                                        "compensation or covenants",
    "changes_over_five_years": "list of the material changes over the five years",
    "auditor_by_year": "object: fiscal year -> audit firm and type of opinion",
    "auditor_changes_or_disagreements": "any change of auditor or disagreement, with year",
    "internal_control_findings": "reports on internal control, material weaknesses, with year ('none disclosed' "
                                 "if none)",
    "management_turnover": "changes of chief executive, chief financial officer, directors or counsel, with year",
    "management_domination": "whether one person or a small group dominates management, and evidence",
    "legal_and_regulatory_proceedings": "proceedings and investigations, with year",
}

S2 = ("Step: write down expectations before seeing any figure (AS 2110.48).\n"
      "You are given only the company profile from the previous step; you have not seen the financial figures and "
      "you will not be given the reports in this step. Based on your understanding of this business, write how you "
      "expect the main relationships among the financial figures to behave over fiscal years {y0} to {t}. Always "
      "include how accounts receivable should move with revenue and how cash flow from operations should compare "
      "with net income; add inventory, deferred revenue, gross margin, operating margin, the allowance for doubtful "
      "accounts and any industry-specific balance where they matter for this business. Give the reason for each.\n\n")
S2_KEYS = {"expectations": "list of objects with keys relationship, expected, reason (at least 4)"}

S3 = ("Step: extract the key figures (analytical procedures need them).\n"
      "For each fiscal year {y0} to {t}, take the figures from the annual report for that same year (the report in "
      "which they were first published). Convert every figure to thousands of U.S. dollars; check the unit stated "
      "in each report (thousands, millions or dollars). Use null for a figure that is not reported; never guess. "
      "Fields: {fields}. Also give revenue by segment or product line where it is reported, and any "
      "industry-specific balance that matters for this business (for example loan-loss allowance and "
      "non-performing loans for a bank, reserves for an insurer). Then, where a later report repeats a prior-year "
      "figure that differs from the figure first published, list it.\n\n")
S3_KEYS = {
    "units_seen": "object: file -> unit stated in that report",
    "years": "object: 'FY<year>' -> object with the fields listed above (numbers in thousands of US dollars or null)",
    "segments": "object: 'FY<year>' -> object segment name -> revenue in thousands of US dollars",
    "industry_specific": "object: 'FY<year>' -> object name -> value in thousands of US dollars",
    "changed_prior_year_figures": "list of objects with keys item, fiscal_year, first_published, as_repeated, "
                                  "repeated_in_file, reason_given",
}

S4 = ("Step: compare the figures with the expectations (AS 2110.46-.48, AS 2810 Appendix C).\n"
      "Below are your expectations, written before you saw any figure, and the figures and ratios computed by a "
      "program from the extracted figures (you are not given the reports in this step). For each expectation, say "
      "whether the figures are consistent with it. Then list every unexpected result: revenue first, then "
      "receivables, cash flow against earnings, margins, inventory, allowances, and anything else that moved in a "
      "way the business profile does not explain. Also note figures a later report changed.\n\n"
      "Ratios: growth = change on the previous year; dso = receivables / revenue * 365; inventory_days = inventory "
      "/ cost of sales * 365; accruals_to_assets = (net income - cash flow from operations) / total assets; "
      "allowance_ratio = allowance / receivables; debt_to_assets = total debt / total assets.\n\n{table}\n\n")
S4_KEYS = {
    "checks": "list of objects with keys expectation, observed, consistent (true or false)",
    "unexpected": "list of objects with keys item, years, observed, why_unexpected, size (large, moderate or small)",
}

S5 = ("Step: fraud brainstorming and fraud risk factors (AS 2110.52, .65-.69).\n"
      "Set aside any belief that management is honest. First go through the fraud risk factors in three groups: "
      "incentives or pressures, opportunities, attitudes or rationalisations (for example: pressure to meet "
      "expectations or covenants, earnings growth without cash flow, need for financing, compensation tied to "
      "targets; significant estimates, complex or year-end transactions, related parties, weak oversight, high "
      "turnover; disputes with auditors, aggressive forecasts, history of violations). For each factor you find, "
      "quote the passage and give the file. One of the three groups can be enough to indicate a fraud risk.\n"
      "Then write specific hypotheses of how management of this company could have misstated the fiscal-{t} "
      "statements and concealed it. You must cover: (a) improper revenue recognition: name which revenue streams "
      "or transactions and how; if you judge revenue fraud implausible for this company, give no revenue "
      "hypothesis and say why in revenue_rebuttal; (b) bias in accounting estimates; (c) significant unusual "
      "transactions or related-party transactions; (d) omitted, incomplete or inaccurate disclosures; (e) any other "
      "account the earlier steps point to. Write 4 to 6 hypotheses, most important first. For each, write what you "
      "would expect to find in these reports if it were true, and what if it were false.\n\n")
S5_KEYS = {
    "risk_factors": "list of objects with keys group (incentive_pressure, opportunity or attitude), factor, file, "
                    "quote",
    "hypotheses": "list of objects with keys id (H1, H2, ...), area (revenue, estimates, unusual_transactions, "
                  "disclosure or other), account, how, concealment, if_true, if_false",
    "revenue_rebuttal": "null, or why revenue fraud is implausible for this company",
}

S6 = ("Step: test one hypothesis against the reports (AS 2401.52-.67).\n"
      "Hypothesis to test:\n{hypothesis}\n\n{procedure}\n"
      "Look for what the hypothesis says should be seen if it were true and if it were false. Use python3 for any "
      "arithmetic. Fraud is concealed, so public reports rarely contain direct proof of it; do not require proof. "
      "Judge instead how much more or less likely your findings are if the hypothesis is true than if the "
      "statements are honest. A management explanation removes a finding only if other figures or disclosures in "
      "the reports corroborate it (AS 2810.08); an explanation that is merely plausible does not, and you should "
      "not be satisfied with less than persuasive evidence (AS 2401.13). Risk-factor boilerplate by itself is not "
      "a finding.\n\n")
PROCEDURES = {
    "revenue": "Procedure for revenue (AS 2401.54): analyse revenue by segment, product line or quarter where "
               "reported and compare with prior years; compare revenue with receivables, deferred revenue, cash "
               "collected and cost of sales; read the revenue-recognition notes and any change in them; look for "
               "year-end concentration, bill-and-hold, side agreements, rights of return, barter or round-trip "
               "transactions.",
    "estimates": "Procedure for estimates, a retrospective review (AS 2401.64, AS 2810.27): for each significant "
                 "estimate (allowances for receivables or loans, inventory reserves, warranty, returns, "
                 "restructuring, impairment, contingencies), compare what was provided in earlier years with what "
                 "happened later (write-offs, usage, reversals) as shown in the notes and valuation schedules, and "
                 "note changes in assumptions. Ask whether the estimates moved in the direction that helped "
                 "earnings, or swung from one end of the reasonable range to the other.",
    "unusual_transactions": "Procedure for significant unusual transactions (AS 2401.66-.67): find transactions "
                            "unusual in timing, size or nature, especially near the year end, with related parties "
                            "or with unconsolidated entities. For each, ask whether the form is overly complex, "
                            "whether it lacks economic substance, whether the other party seems able to pay, and "
                            "whether it helped the company meet a target.",
    "disclosure": "Procedure for disclosures (AS 2110.67): given what the business and the figures imply, list "
                  "what you would expect the reports to disclose (for example revenue-recognition terms, "
                  "concentrations, related parties, commitments, contingencies, segment data, changes in estimates) "
                  "and check whether it is there; note what is missing, vague or changed from earlier years.",
    "other": "Procedure: test the account named in the hypothesis with the figures, the notes and management's "
             "discussion across the five years.",
}
S6_KEYS = {
    "id": "the hypothesis id",
    "tests_done": "list of what you checked, each one sentence",
    "assessment": "one of strongly_towards_fraud, towards_fraud, neutral, towards_honest, strongly_towards_honest",
    "corroboration": "for each management explanation you relied on: what in the reports corroborates it, or "
                     "'not corroborated'",
    "evidence": "list of objects with keys file, item, detail (figures or short quotes)",
    "innocent_explanation": "the most plausible explanation that does not involve fraud, or null",
}

S7 = ("Step: revise the assessment (AS 2110.74).\n"
      "You are given all earlier results and no reports. Does anything found in the tests contradict the earlier "
      "view of the company, the expectations or the hypotheses? Is there an unexpected result or risk factor that "
      "no hypothesis has tested? If so, write at most {n} further hypotheses to test, in the same form as before; "
      "otherwise give an empty list.\n\n")
S7_KEYS = {
    "contradictions": "what contradicts the earlier view, or null",
    "further_hypotheses": "list (at most {n}) of objects with keys id (F1, F2), area, account, how, concealment, "
                          "if_true, if_false",
}

S8 = ("Step: overall evaluation (AS 2810.05-.09, .24-.28).\n"
      "Read management's explanations in the reports for the unexpected results listed earlier, and judge whether "
      "each is corroborated by other figures or disclosures (AS 2810.08); an explanation that is plausible but not "
      "corroborated does not remove the finding (AS 2401.13). Consider the innocent explanations too (AS 2401.11), "
      "and remember that risk-factor boilerplate by itself is not a finding. Fraud is concealed, so do not require "
      "direct proof: weigh the assessments of the hypotheses and the risk factors, and judge how strongly the "
      "findings taken together point towards or against fraudulent misstatement of the fiscal-{t} statements. Use "
      "the whole range of probabilities: findings that point clearly towards fraud deserve a much higher "
      "probability than findings that are explained and corroborated. You must "
      "search and read the reports with Grep or Read before answering; an answer given without reading them is "
      "rejected.\n\n")


def subset():
    """The 10 pairs of the first trial: random draw, fixed seed, from the 30 matched pairs."""
    cs = pilot.cases()
    cs["pair"] = cs.id.map(pilot.pair_ids())
    pairs = sorted(cs.pair.unique())
    chosen = sorted(np.random.default_rng(SEED).choice(pairs, N_PAIRS, replace=False).tolist())
    return cs[cs.pair.isin(chosen)].reset_index(drop=True)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def ratios(years):
    """Ratio table computed by code from the extracted figures (S3)."""
    rows = []
    for k in sorted(years):
        f = {x: num((years[k] or {}).get(x)) for x in FIELDS}
        cogs = f["cost_of_sales"]
        if cogs is None and f["revenue"] is not None and f["gross_profit"] is not None:
            cogs = f["revenue"] - f["gross_profit"]
        div = lambda a, b: a / b if a is not None and b not in (None, 0) else None
        r = {"year": k, **f,
             "dso": div(f["accounts_receivable"], f["revenue"]) and div(f["accounts_receivable"], f["revenue"]) * 365,
             "inventory_days": div(f["inventory"], cogs) and div(f["inventory"], cogs) * 365,
             "gross_margin": div(f["revenue"] - cogs, f["revenue"]) if cogs is not None and f["revenue"] else None,
             "operating_margin": div(f["operating_income"], f["revenue"]),
             "accruals_to_assets": div(f["net_income"] - f["cash_flow_from_operations"], f["total_assets"])
             if f["net_income"] is not None and f["cash_flow_from_operations"] is not None else None,
             "allowance_ratio": div(f["allowance_for_doubtful_accounts"], f["accounts_receivable"]),
             "debt_to_assets": div(f["total_debt"], f["total_assets"])}
        rows.append(r)
    d = pd.DataFrame(rows).set_index("year").astype(float)
    for x in ["revenue", "accounts_receivable", "inventory", "net_income", "cash_flow_from_operations",
              "total_assets"]:
        prev = d[x].shift(1)
        d[f"{x}_growth"] = np.where(prev.abs() > 0, (d[x] - prev) / prev.abs(), np.nan)
    return d


def table_text(d):
    return d.T.to_string(float_format=lambda v: f"{v:,.3f}" if abs(v) < 10 else f"{v:,.0f}", na_rep="n/a")


def check(step, js, extra=None):
    """Return None if the answer passes, else the reason. Checks only form and completeness, never content."""
    if not isinstance(js, dict):
        return "no JSON object found"
    if step == "S1":
        empty = [k for k in S1_KEYS if not js.get(k)]
        if empty:
            return f"empty or missing keys: {empty}"
        if not isinstance(js["auditor_by_year"], dict) or len(js["auditor_by_year"]) < 3:
            return "auditor_by_year must give at least 3 years"
    elif step == "S2":
        e = js.get("expectations")
        if not isinstance(e, list) or len(e) < 4 or not all(isinstance(x, dict) and x.get("expected") for x in e):
            return "expectations must be a list of at least 4 objects with relationship, expected, reason"
    elif step == "S3":
        y = js.get("years")
        if not isinstance(y, dict):
            return "years must be an object"
        good = [k for k, v in y.items() if isinstance(v, dict) and all(
            num(v.get(x)) is not None for x in ("revenue", "net_income", "total_assets"))]
        if len(good) < 3:
            return "revenue, net_income and total_assets must be found for at least 3 fiscal years"
    elif step == "S4":
        if not isinstance(js.get("checks"), list) or not js["checks"] or not isinstance(js.get("unexpected"), list):
            return "checks must be a non-empty list and unexpected a list"
    elif step == "S5":
        h = js.get("hypotheses")
        if not isinstance(h, list) or not 4 <= len(h) <= 6 or not all(isinstance(x, dict) for x in h):
            return "hypotheses must be a list of 4 to 6 objects"
        areas = {str(x.get("area")) for x in h}
        need = {"estimates", "unusual_transactions", "disclosure"} | (set() if js.get("revenue_rebuttal")
                                                                       else {"revenue"})
        if need - areas:
            return f"hypotheses must cover the areas {sorted(need - areas)} (or give revenue_rebuttal for revenue)"
        if not all(x.get("if_true") and x.get("if_false") for x in h):
            return "every hypothesis needs if_true and if_false"
        if not isinstance(js.get("risk_factors"), list):
            return "risk_factors must be a list"
    elif step == "S6":
        if js.get("assessment") not in ASSESSMENTS:
            return "assessment must be one of " + ", ".join(ASSESSMENTS)
        if not js.get("tests_done"):
            return "tests_done must not be empty"
    elif step == "S7":
        f = js.get("further_hypotheses")
        if not isinstance(f, list) or len(f) > MAX_FURTHER:
            return f"further_hypotheses must be a list of at most {MAX_FURTHER}"
    elif step == "S8":
        if pilot.prob(js) is None:
            return "prob must be a number between 0 and 1"
    return None


def keys_text(keys, n=MAX_FURTHER):
    return "\n".join(f'- "{k}": {v.format(n=n)}' for k, v in keys.items())


class Case:
    def __init__(self, c):
        self.c, self.t, self.y0 = c, int(c.t), int(c.t) - build.YEARS + 1
        self.docs = pilot.own_reports(c.id, self.t, range(self.y0, self.t + 1))
        self.ctx = CONTEXT.format(y0=self.y0, t=self.t, files=", ".join(self.docs), marks=pilot.MARKS_FULL)
        self.role = ROLE.format(t=self.t)
        self.steps, self.res = [], {}

    def call(self, step, body, keys, files, notes=None, tag=None):
        prompt = (self.ctx if files else "") + self.role + (NOTES.format(notes=notes) if notes else "") + body + \
            JSON_END.format(keys=keys_text(keys))
        flags = dq.AGENT_FLAGS if files else llm.OFFLINE
        name = tag or step
        rec = {"step": name, "ok": False}
        for attempt in (1, 2):
            p = prompt if attempt == 1 else prompt + f"\n\nYour previous answer was rejected: {why}. Answer again."
            try:
                ev, err = pilot.call(p, f"{OUT}/raw/{self.c.id}/{name}_{attempt}.jsonl", flags,
                                     self.docs if files else None)
                v = llm.verify(ev)
                js = llm.extract_json(v["answer"])
            except Exception as ex:
                js, v, ev = None, {}, []
                why = f"call failed ({repr(ex)[:120]})"
            else:
                why = check(step, js) if v.get("completed") else "the call did not complete"
                if why is None and step in MUST_READ and not any(n in ("Read", "Grep") for n, _ in
                                                                  dq.tool_calls(ev)):
                    why = ("you answered without reading the reports; search and read management's explanations "
                           "in the reports with Grep or Read before answering")
            rec.setdefault("calls", []).append({
                "attempt": attempt, "cost_usd": v.get("cost_usd"), "duration_ms": v.get("duration_ms"),
                "num_turns": v.get("num_turns"), "n_tool_calls": len(dq.tool_calls(ev)),
                "served_models": v.get("served_models"), "prompt_chars": len(p), "rejected": why})
            if why is None:
                rec.update(ok=True, answer=js)
                break
            rec["answer"] = js
        self.steps.append(rec)
        return rec["answer"] if rec["ok"] else (js if isinstance(js, dict) else {})

    def run(self):
        dump = lambda **kw: json.dumps(kw, ensure_ascii=False, indent=1)
        s1 = self.call("S1", S1, S1_KEYS, True)
        s2 = self.call("S2", S2.format(y0=self.y0, t=self.t), S2_KEYS, False, dump(company_profile=s1))
        s3 = self.call("S3", S3.format(y0=self.y0, t=self.t, fields=", ".join(FIELDS)), S3_KEYS, True)
        try:
            tab = table_text(ratios(s3.get("years") or {}))
        except Exception as ex:                         # figures unusable: carry on without the table
            tab = f"(ratio table could not be computed: {repr(ex)[:100]})"
        self.res["ratio_table"] = tab
        extra = dump(segments=s3.get("segments"), industry_specific=s3.get("industry_specific"),
                     changed_prior_year_figures=s3.get("changed_prior_year_figures"))
        s4 = self.call("S4", S4.format(table=tab + "\n\n" + extra), S4_KEYS, False,
                       dump(company_profile=s1, expectations=s2.get("expectations")))
        base = dump(company_profile=s1, expectations=s2.get("expectations"), comparison=s4) + \
            "\n\nFigures and ratios (computed by a program from the extracted figures):\n" + tab + "\n" + extra
        s5 = self.call("S5", S5.format(t=self.t), S5_KEYS, True, base)
        hyps = [h for h in (s5.get("hypotheses") or []) if isinstance(h, dict)][:MAX_TESTS]
        tests = self.test(hyps, base)
        s7 = self.call("S7", S7.format(n=MAX_FURTHER), S7_KEYS, False,
                       base + "\n\n" + dump(risk_factors=s5.get("risk_factors"), hypotheses=hyps,
                                            revenue_rebuttal=s5.get("revenue_rebuttal"), tests=tests))
        further = [h for h in (s7.get("further_hypotheses") or []) if isinstance(h, dict)][:MAX_FURTHER]
        tests += self.test(further, base)
        s8 = self.call("S8", S8.format(t=self.t), {
            "red_flags": "a short list of the most important warning signs you found, possibly empty",
            "reasoning": "brief",
            "prob": f"a number between 0 and 1 with two decimals: your probability that the fiscal-{self.t} "
                    f"statements were fraudulently misstated"}, True,
            base + "\n\n" + dump(risk_factors=s5.get("risk_factors"), hypotheses=hyps + further,
                                 revenue_rebuttal=s5.get("revenue_rebuttal"), tests=tests,
                                 revision=s7.get("contradictions")))
        return s8

    def test(self, hyps, base):
        def one(h):
            proc = PROCEDURES.get(str(h.get("area")), PROCEDURES["other"])
            return self.call("S6", S6.format(hypothesis=json.dumps(h, ensure_ascii=False, indent=1),
                                             procedure=proc), S6_KEYS, True, base, tag=f"S6_{h.get('id')}")
        with cf.ThreadPoolExecutor(3) as ex:
            return list(ex.map(one, hyps))


def run(ids=None, limit=None, workers=2):
    cs = subset()
    if ids:
        cs = cs[cs.id.isin(ids)]
    cs = cs[:limit]
    os.makedirs(f"{OUT}/steps", exist_ok=True)
    path = f"{OUT}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["id"]] = r

    def one(c):
        k = Case(c)
        final = k.run()
        calls = [x for s in k.steps for x in s.get("calls", [])]
        with open(f"{OUT}/steps/{c.id}.json", "w", encoding="utf-8") as fh:
            json.dump({"id": c.id, "steps": k.steps, "ratio_table": k.res.get("ratio_table")}, fh,
                      ensure_ascii=False, indent=1)
        return {"id": c.id, "arm": ARM, "version": VERSION, "prob": pilot.prob(final), "parsed": final,
                "steps_ok": {s["step"]: s["ok"] for s in k.steps}, "n_calls": len(calls),
                "cost_usd": sum(x["cost_usd"] or 0 for x in calls),
                "duration_ms_sum": sum(x["duration_ms"] or 0 for x in calls),
                "n_tool_calls": sum(x["n_tool_calls"] for x in calls),
                "served_models": sorted({m for x in calls for m in (x["served_models"] or [])})}

    todo = [c for c in cs.itertuples() if (done.get(c.id) or {}).get("prob") is None]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(rec["id"], "prob", rec["prob"], "cost", round(rec["cost_usd"], 2), "calls", rec["n_calls"],
                  "all steps ok", all(rec["steps_ok"].values()), flush=True)
    with open(path, "w", encoding="utf-8") as fh:
        for cid in pilot.cases().id:
            if cid in done:
                fh.write(json.dumps(done[cid], ensure_ascii=False) + "\n")


def report():
    cs = subset()
    d = pd.DataFrame([json.loads(l) for l in open(f"{OUT}/preds.jsonl", encoding="utf-8")]).set_index("id")
    cs[ARM] = cs.id.map(d.prob)
    arms = [ARM]
    for a in ["single_5y", "agent_5y", "name_only"]:
        p = f"{pilot.OUT}/{a}/preds.jsonl"
        if os.path.exists(p):
            cs[a] = cs.id.map(pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")]).set_index("id").prob)
            arms.append(a)
    full = cs.dropna(subset=arms)
    full = full[full.groupby("pair").id.transform("size") == 2]
    from ..edinet import stats
    rows = []
    dev = set(cs[cs.id.isin(DEV_CASES)].pair)
    for tag, sub in [("all 10 pairs", full), ("8 pairs not used in development", full[~full.pair.isin(dev)])]:
        if sub.empty:
            continue
        for a in arms:
            lo, hi = pilot.pair_boot(sub, a)
            fh = sum(p[p.label == 1][a].iloc[0] > p[p.label == 0][a].iloc[0] for _, p in sub.groupby("pair"))
            ties = sum(p[p.label == 1][a].iloc[0] == p[p.label == 0][a].iloc[0] for _, p in sub.groupby("pair"))
            rows.append({"set": tag, "arm": a, "n": len(sub), "pairs": sub.pair.nunique(),
                         "auc": stats.auc(sub.label.values, sub[a].values), "ci_lo": lo, "ci_hi": hi,
                         "pairs_fraud_higher": int(fh), "pairs_tied": int(ties),
                         "mean_prob_fraud": sub[sub.label == 1][a].mean(),
                         "mean_prob_control": sub[sub.label == 0][a].mean()})
    steps = pd.DataFrame([{"id": i, **r} for i, r in d.steps_ok.items()]).set_index("id")
    comp = pd.DataFrame({"cases": steps.notna().sum(), "passed": steps.fillna(False).astype(bool).sum()})
    cost = d[["cost_usd", "n_calls", "n_tool_calls", "duration_ms_sum"]].describe().T
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    pd.DataFrame(rows).to_csv(f"{OUT}/tables/auc_10pairs.csv", index=False)
    comp.to_csv(f"{OUT}/tables/steps_passed.csv")
    cost.to_csv(f"{OUT}/tables/cost.csv")
    cs[["id", "label", "t", "pair"] + arms].to_csv(f"{OUT}/tables/probs.csv", index=False)
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    print(comp.to_string())
    print(cost.round(2).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["subset", "run", "report"])
    ap.add_argument("--ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    if a.cmd == "subset":
        print(subset()[["id", "label", "t", "sic2", "pair"]].to_string(index=False))
    elif a.cmd == "run":
        run(a.ids.split(",") if a.ids else None, a.limit, a.workers)
    else:
        report()
