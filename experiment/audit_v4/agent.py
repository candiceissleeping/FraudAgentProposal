"""Audit agent version 4 (design: results/audit_v4/design.md). Same model, task and answer format as the US fraud
pilot (branch claude/edinet-agent-1201, experiment/fraudus/); built on audit agent v3 (audit_agent.py at d20dd89).

  python -m experiment.audit_v4.agent run c004 --tenk-dir <folder with <case>/FY<year>.txt>
  python -m experiment.audit_v4.agent show c004

What changes from v3 (design section 3), and only this:
  A  S8 no longer gives the probability that is scored. It lists the anomalies, whether each is explained by
     independent evidence, the fraud-triangle categories and the program's external flags; the program computes
     the score from that list (design 7.3). S8 still gives a probability (prob_model), reported as secondary.
  B  filings other than the annual reports (10-Q, 8-K, NT, DEF 14A, Form 4, SEC comment letters), all filed on or
     before T, are files the steps can read (built by experiment/audit_v4/external.py); program indicators
     (quarterly table, F-score, M-score, Benford, industry ratios) are added to the figures. S6 asks whether an
     anomaly is explained by independent evidence, not whether the findings lean towards fraud or honesty.
  C  the one-year single prompt's answer (first impression) is given to S5 and enters the score.
S0 (document index) is built by this program, not by the model (design change log, 2026-12-08).
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import numpy as np
import pandas as pd

VERSION = 4
MODEL = "claude-sonnet-5-5"
SYSTEM = "You are a financial analyst."                         # same system prompt as the pilot
OFFLINE = ["--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
AGENT_FLAGS = ["--tools", "Read,Grep,Bash", "--allowedTools", "Read", "Grep", "Bash(python3:*)",
               "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]
STREAM = ["--output-format", "stream-json", "--verbose"]
DATA = "data/audit_v4"
OUT = "results/audit_v4/runs"
FIRST_IMPRESSION = "results/fraudus/pilot_full/single_1y/preds.jsonl"
YEARS = 5
MAX_TESTS, MAX_FURTHER = 6, 2
MUST_READ = {"S8"}
EXPLAINED = ("yes", "partly", "no")
SIZES = {"large": 3, "moderate": 2, "small": 1}
UNEXPLAINED = {"no": 1.0, "partly": 0.5, "yes": 0.0}

FIELDS = ["revenue", "cost_of_sales", "gross_profit", "sga_expense", "operating_income", "net_income",
          "cash_flow_from_operations", "capital_expenditure", "accounts_receivable", "allowance_for_doubtful_accounts",
          "inventory", "total_current_assets", "total_assets", "total_current_liabilities", "total_debt",
          "shareholders_equity", "deferred_revenue",
          # added in v4 for the F-score and M-score
          "cash_and_equivalents", "short_term_investments", "long_term_investments", "ppe_net",
          "depreciation_amortization", "total_liabilities", "current_portion_of_debt", "long_term_debt",
          "preferred_stock", "proceeds_from_issuing_shares_or_debt"]
BANK_FIELDS = ["total_loans", "allowance_for_loan_losses", "provision_for_loan_losses", "net_charge_offs",
               "nonaccrual_loans", "loans_90_days_past_due_still_accruing", "troubled_debt_restructurings",
               "impaired_loans", "specific_allowance_on_impaired_loans", "other_real_estate_owned", "total_deposits",
               "net_interest_income", "noninterest_income", "securities_gains", "total_risk_based_capital_ratio"]
INSURANCE_FIELDS = ["premiums_earned", "losses_and_loss_adjustment_expenses", "loss_reserves",
                    "prior_year_reserve_development", "net_investment_income", "realized_investment_gains"]
Q_FIELDS = ["revenue", "net_income", "cash_flow_from_operations_year_to_date", "accounts_receivable", "inventory"]
Q_BANK = ["provision_for_loan_losses", "net_charge_offs", "allowance_for_loan_losses", "nonaccrual_loans",
          "other_real_estate_owned", "total_loans"]


def industry(sic):
    s = int(sic or 0) // 100
    return "bank" if s in (60, 61) else "insurance" if s in (63, 64) else "general"


# ---------------------------------------------------------------- prompts
CONTEXT = (
    "The files in the current directory are public filings of a U.S.-listed company, all filed on or before {T}, "
    "the date its fiscal-{t} annual report was filed:\n"
    "- {tenk}: the annual reports (SEC Form 10-K) for fiscal years {y0} to {t}. {marks}.\n"
    "- external/: filings other than the annual reports, collected by a program: external/events.md (a time line "
    "of all of them, read it first), external/10q/ (quarterly reports, Form 10-Q; '_amended' marks an amendment), "
    "external/amend/ (amended annual reports, Form 10-K/A, if any), external/8k/ (current reports, "
    "Form 8-K, with press releases), external/nt/ (notifications of late filing), external/proxy/ (proxy "
    "statements, DEF 14A), external/letters/ (SEC staff comment letters and the company's responses), "
    "external/form4.csv and external/form4_quarterly.csv (trades by officers and directors), and the tables "
    "external/8k_events.csv, external/letters.csv, external/nt.csv, external/proxy_index.csv.\n"
    "- index.md: headings with line numbers in every annual and quarterly report and proxy statement, made by a "
    "program; use it to go straight to a section.\n"
    "The files are long, so search and read selectively with Grep and Read, and run python3 (Bash tool) for any "
    "arithmetic. Do not use any other source.\n\n")
MARKS = ("In each annual report the Form 10-K and, where one was filed, the annual report to shareholders start at "
         "the lines '===== FORM 10-K =====' and '===== ANNUAL REPORT TO SHAREHOLDERS (EXHIBIT 13) ====='; table "
         "cells are separated by ' | ' or by runs of spaces")
ROLE = ("You are carrying out one step of an assessment of the fiscal-{t} financial statements of this company: how "
        "likely is it that they were materially misstated through fraud, of the kind that later leads the U.S. "
        "Securities and Exchange Commission to bring an accounting enforcement action covering that year? The "
        "assessment follows the way an auditor assesses the risk of material misstatement due to fraud under the "
        "U.S. public-company auditing standards (PCAOB AS 2110 and AS 2401), but it rests only on the company's "
        "public filings: there are no interviews, journal entries, confirmations or internal documents.\n\n")
NOTES = "Results of the earlier steps:\n<notes>\n{notes}\n</notes>\n\n"
JSON_END = "When you are done, respond with a JSON object in a ```json block with exactly these keys:\n{keys}"
INDEPENDENT = (
    "Sources differ in how far management controls them. Management's own statements: the narrative of the annual "
    "and quarterly reports (business description, MD&A, risk factors, notes written by management), press "
    "releases, letters to shareholders and the proxy statement's narrative. Independent of management: the "
    "auditor's report and the auditor's statements in an 8-K on a change of auditor; SEC comment letters; "
    "agreements, orders or examinations by regulators; actions by lenders, rating agencies, exchanges or courts; "
    "trades reported on Form 4; late-filing notices as facts (not their stated reasons); figures that must "
    "reconcile across statements or across filings; and the program's indicators.\n")

S1 = ("Step: understand the company, and its governance and controls as far as the filings show.\n"
      "Read external/events.md first. Then read the business description, management's discussion and analysis, "
      "the notes on accounting policies, the auditor's report, and the sections on legal proceedings, changes in "
      "accountants and controls, in all five annual reports; and in the latest proxy statement the executive "
      "compensation (including bonus targets), related-party transactions, audit fees and board sections "
      "(external/proxy_index.csv gives their lines). Be specific to this company; quote figures or terms where they "
      "matter.\n\n")
S1_KEYS = {
    "industry_and_competition": "industry, competitive conditions and how they changed",
    "revenue_sources": "main products or services and how much each contributes",
    "revenue_recognition": "when and how revenue is recognised, and contract terms that affect it",
    "customers_and_suppliers": "key customers and suppliers, concentration",
    "financing_and_covenants": "debt, covenants, regulatory capital requirements, recent or planned issues",
    "investments_acquisitions_unconsolidated": "significant investments, acquisitions, unconsolidated entities",
    "judgemental_policies_and_estimates": "list of the accounting policies and estimates that need most judgement",
    "performance_measures_and_targets": "measures management, lenders, regulators or analysts focus on; targets "
                                        "tied to compensation or covenants (from the proxy statement)",
    "changes_over_five_years": "list of the material changes over the five years",
    "auditor_by_year": "object: fiscal year -> audit firm and type of opinion",
    "auditor_changes_or_disagreements": "any change of auditor or disagreement, with year",
    "internal_control_findings": "reports on internal control, material weaknesses, with year ('none disclosed' "
                                 "if none)",
    "management_turnover": "changes of chief executive, chief financial officer, directors or counsel, with year",
    "management_domination": "whether one person or a small group dominates management, and evidence",
    "legal_and_regulatory_proceedings": "proceedings, investigations and regulatory agreements, with date",
    "external_events": "list of the events in the filings other than the annual reports that matter for this "
                       "assessment (late filings, auditor changes, regulatory actions, SEC comment letters and what "
                       "they asked, insider trades, dividend changes), each with date and file",
}

S2 = ("Step: write down expectations before seeing any figure (AS 2110.48).\n"
      "You are given only the company profile from the previous step; you have not seen the financial figures and "
      "you will not be given the filings in this step. Based on your understanding of this business, write how you "
      "expect the main relationships among the financial figures to behave over fiscal years {y0} to {t}. {module}"
      "Give the reason for each.\n\n")
MODULE = {
    "general": "Always include how accounts receivable should move with revenue and how cash flow from operations "
               "should compare with net income; add inventory, deferred revenue, gross margin, operating margin, the "
               "allowance for doubtful accounts and any industry-specific balance where they matter for this "
               "business. ",
    "bank": "This is a bank, so the usual working-capital relationships do not apply. Always include how these "
            "should move with the credit conditions the profile describes: allowance for loan losses / total loans; "
            "allowance / nonaccrual loans; provision / average loans; net charge-offs / average loans; provision "
            "against net charge-offs; other real estate owned; impaired loans and the specific allowance on them; "
            "troubled debt restructurings; net interest income against loans and deposits; securities gains as a "
            "share of pre-tax income; regulatory capital. ",
    "insurance": "This is an insurer, so the usual working-capital relationships do not apply. Always include how "
                 "these should move: loss reserves / premiums earned; prior-year reserve development; loss ratio and "
                 "combined ratio; net investment income and realised gains as a share of pre-tax income. ",
}
S2_KEYS = {"expectations": "list of objects with keys relationship, expected, reason (at least 4)"}

S3 = ("Step: extract the key annual figures (analytical procedures need them).\n"
      "For each fiscal year {y0} to {t}, take the figures from the annual report for that same year (the report in "
      "which they were first published). Convert every figure to thousands of U.S. dollars; check the unit stated "
      "in each report (thousands, millions or dollars). Use null for a figure that is not reported; never guess. "
      "Fields: {fields}. Also give revenue by segment or product line where it is reported{ind}. Then, where a "
      "later report repeats a prior-year figure that differs from the figure first published, list it.\n\n")
S3_KEYS = {
    "units_seen": "object: file -> unit stated in that report",
    "years": "object: 'FY<year>' -> object with the fields listed above (numbers in thousands of US dollars or null)",
    "segments": "object: 'FY<year>' -> object segment name -> revenue in thousands of US dollars",
    "industry_specific": "object: 'FY<year>' -> object with the industry fields listed above (thousands of US "
                         "dollars, ratios as decimals) or an empty object if none were asked",
    "changed_prior_year_figures": "list of objects with keys item, fiscal_year, first_published, as_repeated, "
                                  "repeated_in_file, reason_given",
}
S3Q = ("Step: extract quarterly figures from the quarterly reports in external/10q/.\n"
       "For fiscal years {t1} and {t}, take from each quarterly report (first, second and third quarter) the "
       "figures for that quarter: {fields}. Flows (revenue, net income{bank_flows}) are for the three months of "
       "the quarter; cash flow from operations is year to date, as the cash-flow statement shows it; balances are "
       "at the quarter's end. Revenue means total revenue as the annual figures define it{rev_bank}. Convert to "
       "thousands of U.S. dollars. Use null for a figure that is not reported; never guess. The fourth quarter "
       "will be computed by a program from the annual figures.\n\n")
S3Q_KEYS = {"quarters": "object: '<fiscal year>Q<1-3>' -> object with the fields listed above and 'file'"}

S4 = ("Step: compare the figures with the expectations (AS 2110.46-.48, AS 2810 Appendix C).\n"
      "Below are your expectations, written before you saw any figure, and the figures, ratios and indicators "
      "computed by a program from the extracted figures and the filings (you are not given the filings in this "
      "step). For each expectation, say whether the figures are consistent with it. Then list every unexpected "
      "result: revenue first, then receivables, cash flow against earnings, margins, inventory, allowances and "
      "reserves, the quarterly pattern (especially the fourth quarter), and anything else that moved in a way the "
      "business profile does not explain. Also note figures a later report changed, and what the indicators "
      "show.\n\n{table}\n\n")
S4_KEYS = {
    "checks": "list of objects with keys expectation, observed, consistent (true or false)",
    "unexpected": "list of objects with keys item, years, observed, why_unexpected, size (large, moderate or small)",
}

S5 = ("Step: fraud brainstorming and fraud risk factors (AS 2110.52, .65-.69).\n"
      "Set aside any belief that management is honest. First go through the fraud risk factors in three groups: "
      "incentives or pressures, opportunities, attitudes or rationalisations (for example: pressure to meet "
      "expectations, covenants or regulatory capital requirements, earnings growth without cash flow, need for "
      "financing, compensation tied to targets; significant estimates, complex or year-end transactions, related "
      "parties, weak oversight, high turnover; disputes with auditors or regulators, late filings, repeated SEC "
      "comments on the same account, aggressive forecasts, insider selling, history of violations). Use the "
      "filings other than the annual reports as well (external/events.md). For each factor you find, quote the "
      "passage and give the file. One of the three groups can be enough to indicate a fraud risk.\n"
      "A first reading of the fiscal-{t} annual report alone, made separately, gave this view (use it as one more "
      "input to check, not as a conclusion):\n<first_reading>\n{first}\n</first_reading>\n"
      "Then write specific hypotheses of how management of this company could have misstated the fiscal-{t} "
      "statements and concealed it. You must cover: (a) improper revenue recognition: name which revenue streams "
      "or transactions and how; if you judge revenue fraud implausible for this company, give no revenue "
      "hypothesis and say why in revenue_rebuttal; (b) bias in accounting estimates; (c) significant unusual "
      "transactions or related-party transactions; (d) omitted, incomplete or inaccurate disclosures; (e) any other "
      "account the earlier steps point to. Write 4 to 6 hypotheses, most important first. For each, write what you "
      "would expect to find in the filings if it were true, and what if it were false, naming where an independent "
      "source could show it.\n\n")
S5_KEYS = {
    "risk_factors": "list of objects with keys group (incentive_pressure, opportunity or attitude), factor, file, "
                    "quote",
    "hypotheses": "list of objects with keys id (H1, H2, ...), area (revenue, estimates, unusual_transactions, "
                  "disclosure or other), account, how, concealment, if_true, if_false",
    "revenue_rebuttal": "null, or why revenue fraud is implausible for this company",
}

S6 = ("Step: test one hypothesis against the filings (AS 2401.52-.67).\n"
      "Hypothesis to test:\n{hypothesis}\n\n{procedure}\n"
      "Look for what the hypothesis says should be seen if it were true and if it were false, in the annual "
      "reports and in the other filings: quarterly reports (is the fourth quarter out of line with the first "
      "three?), current reports, late-filing notices, proxy statements, SEC comment letters and the company's "
      "responses, insider trades. Use python3 for any arithmetic.\n" + INDEPENDENT +
      "The question for this step is whether the anomalies behind the hypothesis are explained by evidence "
      "independent of management. An explanation that rests only on management's own statements does not explain "
      "an anomaly, however plausible it sounds (AS 2810.08, AS 2401.13); write 'partly' when independent evidence "
      "supports part of it. Fraud is concealed, so the absence of direct proof is not evidence of honesty. "
      "Risk-factor boilerplate by itself is not a finding.\n\n")
PROCEDURES = {
    "revenue": "Procedure for revenue (AS 2401.54): analyse revenue by segment, product line and quarter and compare "
               "with prior years; compare revenue with receivables, deferred revenue, cash collected and cost of "
               "sales; read the revenue-recognition notes and any change in them; look for year-end concentration, "
               "bill-and-hold, side agreements, rights of return, barter or round-trip transactions.",
    "estimates": "Procedure for estimates, a retrospective review (AS 2401.64, AS 2810.27): for each significant "
                 "estimate (allowances for receivables or loans, inventory reserves, warranty, returns, "
                 "restructuring, impairment, contingencies), compare what was provided in earlier periods with what "
                 "happened later (write-offs, usage, reversals) as shown in the notes, the quarterly reports and the "
                 "valuation schedules, and note changes in assumptions. Ask whether the estimates moved in the "
                 "direction that helped earnings, whether the fourth quarter differs, and whether the SEC staff or a "
                 "regulator questioned them.",
    "unusual_transactions": "Procedure for significant unusual transactions (AS 2401.66-.67): find transactions "
                            "unusual in timing, size or nature, especially near the year end or quarter ends, with "
                            "related parties or with unconsolidated entities (the proxy statement lists related-party "
                            "transactions). For each, ask whether the form is overly complex, whether it lacks "
                            "economic substance, whether the other party seems able to pay, and whether it helped the "
                            "company meet a target.",
    "disclosure": "Procedure for disclosures (AS 2110.67): given what the business and the figures imply, list what "
                  "you would expect the filings to disclose (for example revenue-recognition terms, concentrations, "
                  "related parties, commitments, contingencies, regulatory actions, segment data, changes in "
                  "estimates) and check whether it is there; note what is missing, vague, changed from earlier "
                  "years, or disclosed in a current report, a comment letter or a quarterly report but not in the "
                  "annual report.",
    "other": "Procedure: test the account named in the hypothesis with the figures, the notes, management's "
             "discussion and the other filings across the five years.",
}
S6_KEYS = {
    "id": "the hypothesis id",
    "tests_done": "list of what you checked, each one sentence, with the file",
    "anomalies": "list of objects with keys item (the anomaly), explained (yes, partly or no), why (one or two "
                 "sentences)",
    "sources": "list of objects with keys file, kind (management or independent), detail (figures or short quotes)",
    "innocent_explanation": "the most plausible explanation that does not involve fraud, or null",
}

S7 = ("Step: revise the assessment (AS 2110.74).\n"
      "You are given all earlier results and no filings. Does anything found in the tests contradict the earlier "
      "view of the company, the expectations or the hypotheses? List the concerns that the tests did not resolve "
      "and those they made stronger, not only those they weakened. Is there an unexpected result, risk factor or "
      "external event that no hypothesis has tested? If so, write at most {n} further hypotheses to test, in the "
      "same form as before; otherwise give an empty list.\n\n")
S7_KEYS = {
    "contradictions": "what contradicts the earlier view, or null",
    "unresolved": "list of concerns the tests did not resolve",
    "strengthened": "list of concerns the tests made stronger",
    "weakened": "list of concerns the tests weakened, each with the independent evidence that weakened it",
    "further_hypotheses": "list (at most {n}) of objects with keys id (F1, F2), area, account, how, concealment, "
                          "if_true, if_false",
}

S8 = ("Step: overall evaluation (AS 2810.05-.09, .24-.28).\n"
      "Go through every anomaly found in the earlier steps (unexpected results, tests, unresolved and strengthened "
      "concerns). For each, read management's explanation in the filings and decide whether it is explained by "
      "evidence independent of management; keep the test's answer unless you give a reason to change it. Merge "
      "anomalies that are the same issue.\n" + INDEPENDENT +
      "Then mark which groups of the fraud triangle are present, each with evidence. Then decide, for each "
      "candidate flag that the program found in the filings (listed below), whether it holds, i.e. whether the "
      "filing shows what the flag says. Finally give your own probability. Fraud is concealed, so do not require "
      "direct proof. You must search and read the filings with Grep or Read before answering; an answer given "
      "without reading them is rejected.\n\nCandidate flags:\n{flags}\n\n")
S8_KEYS = {
    "anomalies": "list of objects with keys item, account_area, size (large, moderate or small), explained (yes, "
                 "partly or no), reason",
    "triangle": "object with keys incentive_pressure, opportunity, attitude; each an object with keys present "
                "(true or false) and evidence",
    "flags": "list of objects with keys flag (as listed), holds (true or false), note",
    "red_flags": "a short list of the most important warning signs you found, possibly empty",
    "reasoning": "brief",
    "prob": "a number between 0 and 1 with two decimals: your probability that the fiscal-{t} statements were "
            "fraudulently misstated",
}


# ---------------------------------------------------------------- program parts (no model)
def num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def div(a, b):
    return a / b if a is not None and b not in (None, 0) else None


def index_md(files):
    """S0: headings with line numbers, by program."""
    pat = re.compile(
        r"(?i)^\s*(part\s+[iv]+\b|item\s+\d{1,2}[a-c]?\b|note\s+\d+|consolidated\s+(balance|statements?)|"
        r"statements?\s+of\s+(income|operations|cash|condition|financial)|report of independent|"
        r"allowance for (loan|credit|doubtful)|non-?performing|impaired loans|other real estate|troubled debt|"
        r"revenue recognition|related part|critical accounting|controls and procedures|material weakness|"
        r"subsequent event|segment|executive compensation|summary compensation|certain relationships|audit fees|"
        r"legal proceedings|risk factors|management's discussion)")
    out = []
    for name in sorted(files):
        if not (name.startswith("FY") or name.startswith(("external/10q/", "external/proxy/"))):
            continue
        seen, rows = set(), []
        for i, line in enumerate(files[name].splitlines(), 1):
            h = line.strip()
            if 3 < len(h) <= 110 and "|" not in h and pat.search(h) and h.lower() not in seen:
                seen.add(h.lower())
                rows.append(f"  {i}: {h}")
        out.append(f"## {name}\n" + "\n".join(rows[:120]))
    return "# Index of headings (line numbers), made by a program\n\n" + "\n\n".join(out) + "\n"


def ratios(years, ind):
    rows = []
    for k in sorted(years):
        f = {x: num((years[k] or {}).get(x)) for x in FIELDS + BANK_FIELDS + INSURANCE_FIELDS}
        r = {"year": k}
        if ind == "bank":
            for x in ["total_loans", "allowance_for_loan_losses", "provision_for_loan_losses", "net_charge_offs",
                      "nonaccrual_loans", "impaired_loans", "specific_allowance_on_impaired_loans",
                      "other_real_estate_owned", "troubled_debt_restructurings", "net_interest_income",
                      "securities_gains", "net_income", "cash_flow_from_operations", "total_assets",
                      "total_deposits", "shareholders_equity"]:
                r[x] = f[x]
            r.update(allowance_to_loans=div(f["allowance_for_loan_losses"], f["total_loans"]),
                     allowance_to_nonaccrual=div(f["allowance_for_loan_losses"], f["nonaccrual_loans"]),
                     provision_to_loans=div(f["provision_for_loan_losses"], f["total_loans"]),
                     charge_offs_to_loans=div(f["net_charge_offs"], f["total_loans"]),
                     provision_to_charge_offs=div(f["provision_for_loan_losses"], f["net_charge_offs"]),
                     specific_allowance_to_impaired=div(f["specific_allowance_on_impaired_loans"], f["impaired_loans"]),
                     oreo_to_assets=div(f["other_real_estate_owned"], f["total_assets"]),
                     loans_to_deposits=div(f["total_loans"], f["total_deposits"]),
                     equity_to_assets=div(f["shareholders_equity"], f["total_assets"]))
        else:
            cogs = f["cost_of_sales"]
            if cogs is None and f["revenue"] is not None and f["gross_profit"] is not None:
                cogs = f["revenue"] - f["gross_profit"]
            for x in ["revenue", "cost_of_sales", "operating_income", "net_income", "cash_flow_from_operations",
                      "accounts_receivable", "allowance_for_doubtful_accounts", "inventory", "total_assets",
                      "total_debt", "shareholders_equity", "deferred_revenue"]:
                r[x] = f[x]
            r.update(dso=div(f["accounts_receivable"], f["revenue"]) and div(f["accounts_receivable"], f["revenue"]) * 365,
                     inventory_days=div(f["inventory"], cogs) and div(f["inventory"], cogs) * 365,
                     gross_margin=div(f["revenue"] - cogs, f["revenue"]) if cogs is not None and f["revenue"] else None,
                     operating_margin=div(f["operating_income"], f["revenue"]),
                     allowance_ratio=div(f["allowance_for_doubtful_accounts"], f["accounts_receivable"]),
                     debt_to_assets=div(f["total_debt"], f["total_assets"]))
            if ind == "insurance":
                r.update(loss_ratio=div(f["losses_and_loss_adjustment_expenses"], f["premiums_earned"]),
                         reserves_to_premiums=div(f["loss_reserves"], f["premiums_earned"]),
                         reserve_development=f["prior_year_reserve_development"])
        r["accruals_to_assets"] = (div(f["net_income"] - f["cash_flow_from_operations"], f["total_assets"])
                                   if f["net_income"] is not None and f["cash_flow_from_operations"] is not None else None)
        rows.append(r)
    d = pd.DataFrame(rows).set_index("year").astype(float)
    for x in ["revenue", "total_loans", "nonaccrual_loans", "accounts_receivable", "inventory", "net_income",
              "cash_flow_from_operations", "total_assets"]:
        if x in d:
            prev = d[x].shift(1)
            d[f"{x}_growth"] = np.where(prev.abs() > 0, (d[x] - prev) / prev.abs(), np.nan)
    return d


def table_text(d):
    return d.T.to_string(float_format=lambda v: f"{v:,.3f}" if abs(v) < 10 else f"{v:,.0f}", na_rep="n/a")


def quarterly(q, years, t, ind):
    """Quarter table; Q4 = annual minus Q1-Q3 for flows, annual minus nine months for cash flow from operations."""
    flows = ["revenue", "net_income"] + (["provision_for_loan_losses", "net_charge_offs"] if ind == "bank" else [])
    bal = ["accounts_receivable", "inventory"] if ind != "bank" else ["allowance_for_loan_losses", "nonaccrual_loans",
                                                                      "other_real_estate_owned", "total_loans"]
    rows = {}
    for y in (t - 1, t):
        fy = {k: num(v) for k, v in ((years or {}).get(f"FY{y}") or {}).items()}
        qs = [{k: num(v) for k, v in ((q or {}).get(f"{y}Q{i}") or {}).items()} for i in (1, 2, 3)]
        for i, qq in enumerate(qs, 1):
            r = {x: qq.get(x) for x in flows + bal}
            ytd = qq.get("cash_flow_from_operations_year_to_date")
            prev = qs[i - 2].get("cash_flow_from_operations_year_to_date") if i > 1 else 0
            r["cash_flow_from_operations"] = ytd - prev if ytd is not None and prev is not None else None
            rows[f"{y}Q{i}"] = r
        r4 = {}
        for x in flows:
            parts = [qq.get(x) for qq in qs]
            r4[x] = fy.get(x) - sum(parts) if fy.get(x) is not None and None not in parts else None
        ytd9 = qs[2].get("cash_flow_from_operations_year_to_date")
        r4["cash_flow_from_operations"] = (fy.get("cash_flow_from_operations") - ytd9
                                           if fy.get("cash_flow_from_operations") is not None and ytd9 is not None else None)
        for x in bal:
            r4[x] = fy.get(x)
        rows[f"{y}Q4 (computed)"] = r4
    d = pd.DataFrame(rows).astype(float)
    share = {}
    for y in (t - 1, t):
        cols = [c for c in d.columns if c.startswith(str(y))]
        for x in ("revenue", "net_income"):
            tot = d.loc[x, cols].sum(min_count=4) if x in d.index else np.nan
            share[f"FY{y} Q4 share of {x}"] = (d.loc[x, cols[-1]] / tot) if tot and not np.isnan(tot) else None
    return d, share


def fscore(years, t):
    """Dechow, Ge, Larson and Sloan (2011), model 1; None where a field is missing."""
    f = {y: {k: num(v) for k, v in ((years or {}).get(f"FY{y}") or {}).items()} for y in (t - 2, t - 1, t)}
    a, b, c = f[t], f[t - 1], f[t - 2]
    def need(*xs):
        return all(d.get(x) is not None for d in (a, b) for x in xs)
    if not need("total_assets", "total_current_assets", "cash_and_equivalents", "total_current_liabilities",
                "total_liabilities", "accounts_receivable", "revenue", "net_income", "ppe_net"):
        return None, "missing fields"
    g = lambda d, k: d.get(k) or 0.0
    def parts(d):
        wc = (d["total_current_assets"] - d["cash_and_equivalents"] - g(d, "short_term_investments")) - \
             (d["total_current_liabilities"] - g(d, "current_portion_of_debt"))
        nco = (d["total_assets"] - d["total_current_assets"] - g(d, "long_term_investments")) - \
              (d["total_liabilities"] - d["total_current_liabilities"] - g(d, "long_term_debt"))
        fin = (g(d, "short_term_investments") + g(d, "long_term_investments")) - \
              (g(d, "long_term_debt") + g(d, "current_portion_of_debt") + g(d, "preferred_stock"))
        return wc, nco, fin
    (w1, n1, f1), (w0, n0, f0) = parts(a), parts(b)
    avg = (a["total_assets"] + b["total_assets"]) / 2
    rsst = ((w1 - w0) + (n1 - n0) + (f1 - f0)) / avg
    ch_rec = (a["accounts_receivable"] - b["accounts_receivable"]) / avg
    ch_inv = (g(a, "inventory") - g(b, "inventory")) / avg
    soft = (a["total_assets"] - a["ppe_net"] - a["cash_and_equivalents"]) / a["total_assets"]
    cs = lambda d, p: d["revenue"] - (d["accounts_receivable"] - p["accounts_receivable"])
    ch_cs = (div(cs(a, b) - cs(b, c), cs(b, c)) if c.get("accounts_receivable") is not None and c.get("revenue") is not None
             else None)
    roa = lambda d, p: d["net_income"] / ((d["total_assets"] + p["total_assets"]) / 2)
    ch_roa = roa(a, b) - roa(b, c) if c.get("total_assets") is not None and c.get("net_income") is not None else None
    issue = 1.0 if g(a, "proceeds_from_issuing_shares_or_debt") > 0 else 0.0
    if ch_cs is None or ch_roa is None:
        return None, "needs three years"
    v = -7.893 + 0.790 * rsst + 2.518 * ch_rec + 1.191 * ch_inv + 1.979 * soft + 0.171 * ch_cs - 0.932 * ch_roa + 1.029 * issue
    p = math.exp(v) / (1 + math.exp(v))
    return p / 0.0037, f"rsst {rsst:.3f}, ch_rec {ch_rec:.3f}, ch_inv {ch_inv:.3f}, soft {soft:.3f}, ch_cs {ch_cs:.3f}, ch_roa {ch_roa:.3f}, issue {issue:.0f}"


def mscore(years, t):
    """Beneish (1999), eight-variable model; None where a field is missing."""
    a = {k: num(v) for k, v in ((years or {}).get(f"FY{t}") or {}).items()}
    b = {k: num(v) for k, v in ((years or {}).get(f"FY{t - 1}") or {}).items()}
    need = ["revenue", "accounts_receivable", "total_current_assets", "ppe_net", "total_assets",
            "depreciation_amortization", "sga_expense", "total_current_liabilities", "net_income",
            "cash_flow_from_operations"]
    if any(d.get(x) is None for d in (a, b) for x in need):
        return None, "missing fields"
    gp = lambda d: d["revenue"] - d["cost_of_sales"] if d.get("cost_of_sales") is not None else d.get("gross_profit")
    if gp(a) is None or gp(b) is None:
        return None, "missing gross profit"
    lt = lambda d: d["total_current_liabilities"] + (d.get("long_term_debt") or 0)
    sec = lambda d: d.get("long_term_investments") or 0
    try:
        dsri = (a["accounts_receivable"] / a["revenue"]) / (b["accounts_receivable"] / b["revenue"])
        gmi = (gp(b) / b["revenue"]) / (gp(a) / a["revenue"])
        aqi = (1 - (a["total_current_assets"] + a["ppe_net"] + sec(a)) / a["total_assets"]) / \
              (1 - (b["total_current_assets"] + b["ppe_net"] + sec(b)) / b["total_assets"])
        sgi = a["revenue"] / b["revenue"]
        depi = (b["depreciation_amortization"] / (b["depreciation_amortization"] + b["ppe_net"])) / \
               (a["depreciation_amortization"] / (a["depreciation_amortization"] + a["ppe_net"]))
        sgai = (a["sga_expense"] / a["revenue"]) / (b["sga_expense"] / b["revenue"])
        lvgi = (lt(a) / a["total_assets"]) / (lt(b) / b["total_assets"])
        tata = (a["net_income"] - a["cash_flow_from_operations"]) / a["total_assets"]
    except ZeroDivisionError:
        return None, "division by zero"
    m = -4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
    return m, f"DSRI {dsri:.2f}, GMI {gmi:.2f}, AQI {aqi:.2f}, SGI {sgi:.2f}, DEPI {depi:.2f}, SGAI {sgai:.2f}, LVGI {lvgi:.2f}, TATA {tata:.3f}"


def benford(text):
    """First-digit test on numbers in table rows of the annual report; MAD with Nigrini's (2012) bands."""
    digits = []
    for line in text.splitlines():
        nums = re.findall(r"(?<![\d.])\(?\$?\s?(\d{1,3}(?:,\d{3})+|\d{3,})(?:\.\d+)?\)?", line)
        if len(nums) < 2:
            continue
        for n in nums:
            v = n.replace(",", "").lstrip("0")
            if v and not (len(v) == 4 and v.startswith(("19", "20"))):     # drop years
                digits.append(int(v[0]))
    n = len(digits)
    if n < 300:
        return None, n, "too few numbers"
    c = Counter(digits)
    mad = sum(abs(c[d] / n - math.log10(1 + 1 / d)) for d in range(1, 10)) / 9
    band = ("close conformity" if mad < 0.006 else "acceptable conformity" if mad < 0.012
            else "marginally acceptable" if mad < 0.015 else "nonconformity")
    return mad, n, band


REGULATOR = re.compile(r"Comptroller|\bOCC\b|FDIC|Federal Deposit|Federal Reserve|Office of Thrift|\bOTS\b|"
                       r"\bSEC\b|Securities and Exchange Commission|Department of Justice|regulator|"
                       r"(state|division of) (banking|financial)|Commissioner|Attorney General")


def candidate_flags(ext, T, t):
    """Flags found by the program in the filings other than the annual reports (design 7.2)."""
    t0 = (dt.date.fromisoformat(T) - dt.timedelta(days=365)).isoformat()
    t6 = (dt.date.fromisoformat(T) - dt.timedelta(days=183)).isoformat()
    out = []
    rd = lambda n: list(csv.DictReader(open(f"{ext}/{n}"))) if os.path.getsize(f"{ext}/{n}") else []
    nt = [r for r in rd("nt.csv") if r["filed"] > t0]
    if nt:
        out.append({"flag": "late_filing_last_year", "found": "; ".join(f"{r['filed']} {r['form']}" for r in nt)})
    ac = [r for r in rd("8k_events.csv") if r["item"] in ("4.01", "4") and r["filed"] > t0]
    if ac:
        out.append({"flag": "auditor_change_last_year", "found": "; ".join(f"{r['filed']} 8-K item {r['item']}" for r in ac)})
    reg = re.compile(r"(?i)written agreement|formal agreement|consent order|cease[- ]and[- ]desist|memorandum of "
                     r"understanding|wells notice|formal (order of )?investigation|subpoena")
    hits = []
    for p in sorted(glob.glob(f"{ext}/8k/*.txt") + glob.glob(f"{ext}/nt/*.txt")):
        text = re.sub(r"\s+", " ", open(p, encoding="utf-8").read())
        for sent in re.split(r"(?<=[.;])\s", text):           # the action and a regulator in the same sentence
            m = reg.search(sent)
            if m and REGULATOR.search(sent):
                hits.append(f"{os.path.relpath(p, ext)} ('{m[0]}')")
                break
    if hits:
        out.append({"flag": "regulatory_or_enforcement_action", "found": "; ".join(hits[:6])})
    def ref_year(r):                                     # fiscal year of the filing a letter is about
        y = re.findall(r"(\d{4})\)", r["refers_to"] or "")
        return int(y[-1]) if y else int(r["filed"][:4]) - 1
    letters = [r for r in rd("letters.csv") if ref_year(r) >= t - 2]      # recent letters only
    threads = Counter(r["refers_to"] for r in letters if r["form"] == "UPLOAD")
    acct = [r for r in letters if r["form"] == "UPLOAD" and threads[r["refers_to"]] >= 2 and
            any(int(r[k]) > 0 for k in ("revenue", "loans_allowance", "estimates_impairment"))]
    if acct:
        out.append({"flag": "sec_comments_on_revenue_or_estimates_two_or_more_rounds",
                    "found": "; ".join(sorted({f"letters on {r['refers_to']}" for r in acct}))})
    q = rd("form4.csv")
    buys = sum(num(r["shares"]) * (num(r["price"]) or 0) for r in q if r["code"] == "P" and r["date"] > t6)
    sells = sum(num(r["shares"]) * (num(r["price"]) or 0) for r in q if r["code"] == "S" and r["date"] > t6)
    if sells > buys:
        out.append({"flag": "insider_net_selling_6_months_before_T", "found": f"sales {sells:,.0f} USD, purchases {buys:,.0f} USD"})
    return out


def score(s8, first_prob):
    """Design 7.3: the score is computed by this program from the structured S8 answer."""
    an = [a for a in (s8.get("anomalies") or []) if isinstance(a, dict)]
    U = sum(SIZES.get(str(a.get("size")).lower(), 1) * UNEXPLAINED.get(str(a.get("explained")).lower(), 1.0) for a in an)
    tri = s8.get("triangle") or {}
    n_tri = sum(1 for k in ("incentive_pressure", "opportunity", "attitude")
                if isinstance(tri.get(k), dict) and tri[k].get("present") is True)
    n_flags = sum(1 for f in (s8.get("flags") or []) if isinstance(f, dict) and f.get("holds") is True)
    E = min(1, U / 10) * 0.6 + n_tri / 3 * 0.2 + min(1, n_flags / 2) * 0.2
    S = 0.5 * E + 0.5 * first_prob if first_prob is not None else None
    return {"U": U, "n_anomalies": len(an), "n_triangle": n_tri, "n_flags": n_flags, "E": round(E, 4),
            "first_impression": first_prob, "score": None if S is None else round(S, 4)}


# ---------------------------------------------------------------- model calls
def load_events(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip().startswith("{")]


def verify(events):
    result = next((e for e in reversed(events) if e.get("type") == "result"), {}) or {}
    models = {(e.get("message") or {}).get("model") for e in events if e.get("type") == "assistant"} - {None}
    return {"answer": str(result.get("result") or ""), "cost_usd": result.get("total_cost_usd"),
            "duration_ms": result.get("duration_ms"), "num_turns": result.get("num_turns"),
            "completed": result.get("subtype") == "success" and result.get("is_error") is False,
            "served_models": sorted(models)}


def tool_calls(events):
    out = []
    for e in events:
        for c in ((e.get("message") or {}).get("content") or []) if e.get("type") == "assistant" else []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                i = c.get("input") or {}
                out.append([c.get("name"), str(i.get("command") or i.get("pattern") or i.get("file_path") or i)[:300],
                            str(i.get("path") or i.get("glob") or "")[:200]])
    return out


def extract_json(text):
    for m in re.findall(r"```json(.*?)```", text, re.DOTALL) or re.findall(r"\{.*\}", text, re.DOTALL):
        for cand in (m.strip(), re.sub(r"[\x00-\x1F\x7F]", "", m.strip())):
            try:
                return json.loads(cand)
            except json.JSONDecodeError:
                continue
    return None


def cli(prompt, raw_path, flags, files=None, timeout=2400):
    cmd = ["claude", "-p", "--model", MODEL, "--system-prompt", SYSTEM, *flags, *STREAM]
    with tempfile.TemporaryDirectory(prefix="audit_v4_jail_") as jail:
        for name, text in (files or {}).items():
            p = os.path.join(jail, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(text)
        r = subprocess.run(cmd, cwd=jail, input=prompt, capture_output=True, text=True, timeout=timeout)
    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
    lines = [l for l in r.stdout.splitlines() if l.strip().startswith("{") and '"type":"stream_event"' not in l[:60]]
    open(raw_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return load_events(raw_path)


def keys_text(keys, **kw):
    return "\n".join(f'- "{k}": {v.format(**kw) if "{" in v else v}' for k, v in keys.items())


def check(step, js, ind="general"):
    """None if the answer passes, else the reason. Form and completeness only, never content."""
    if not isinstance(js, dict):
        return "no JSON object found"
    if step == "S1":
        empty = [k for k in S1_KEYS if not js.get(k)]
        if empty:
            return f"empty or missing keys: {empty}"
    elif step == "S2":
        e = js.get("expectations")
        if not isinstance(e, list) or len(e) < 4 or not all(isinstance(x, dict) and x.get("expected") for x in e):
            return "expectations must be a list of at least 4 objects with relationship, expected, reason"
    elif step == "S3":
        y = js.get("years")
        if not isinstance(y, dict):
            return "years must be an object"
        key = ("total_assets", "net_income", "total_loans") if ind == "bank" else ("revenue", "net_income", "total_assets")
        good = [k for k, v in y.items() if isinstance(v, dict) and all(
            num(v.get(x)) is not None or num((js.get("industry_specific") or {}).get(k, {}).get(x)) is not None
            for x in key)]
        if len(good) < 3:
            return f"{', '.join(key)} must be found for at least 3 fiscal years"
    elif step == "S3Q":
        q = js.get("quarters")
        if not isinstance(q, dict) or len(q) < 3:
            return "quarters must be an object with at least 3 quarters"
    elif step == "S4":
        if not isinstance(js.get("checks"), list) or not js["checks"] or not isinstance(js.get("unexpected"), list):
            return "checks must be a non-empty list and unexpected a list"
    elif step == "S5":
        h = js.get("hypotheses")
        if not isinstance(h, list) or not 4 <= len(h) <= 6 or not all(isinstance(x, dict) for x in h):
            return "hypotheses must be a list of 4 to 6 objects"
        areas = {str(x.get("area")) for x in h}
        need = {"estimates", "unusual_transactions", "disclosure"} | (set() if js.get("revenue_rebuttal") else {"revenue"})
        if need - areas:
            return f"hypotheses must cover the areas {sorted(need - areas)} (or give revenue_rebuttal for revenue)"
        if not all(x.get("if_true") and x.get("if_false") for x in h):
            return "every hypothesis needs if_true and if_false"
    elif step == "S6":
        an = js.get("anomalies")
        if not isinstance(an, list) or not an or not all(isinstance(a, dict) and a.get("explained") in EXPLAINED for a in an):
            return "anomalies must be a non-empty list, each with explained = yes, partly or no"
        if not js.get("tests_done") or not isinstance(js.get("sources"), list):
            return "tests_done must not be empty and sources must be a list"
    elif step == "S7":
        f = js.get("further_hypotheses")
        if not isinstance(f, list) or len(f) > MAX_FURTHER:
            return f"further_hypotheses must be a list of at most {MAX_FURTHER}"
    elif step == "S8":
        an = js.get("anomalies")
        if not isinstance(an, list) or not all(isinstance(a, dict) and a.get("explained") in EXPLAINED and
                                               str(a.get("size")).lower() in SIZES for a in an):
            return "anomalies must be a list, each with size large/moderate/small and explained yes/partly/no"
        tri = js.get("triangle")
        if not isinstance(tri, dict) or not all(isinstance(tri.get(k), dict) and isinstance(tri[k].get("present"), bool)
                                                for k in ("incentive_pressure", "opportunity", "attitude")):
            return "triangle must give present (true or false) for incentive_pressure, opportunity and attitude"
        if not isinstance(js.get("flags"), list) or not all(isinstance(f, dict) and isinstance(f.get("holds"), bool)
                                                            for f in js["flags"]):
            return "flags must be a list of objects with holds true or false"
        p = num(js.get("prob"))
        if p is None or not 0 <= p <= 1:
            return "prob must be a number between 0 and 1"
    return None


# ---------------------------------------------------------------- the case
class Case:
    def __init__(self, case, tenk_dir):
        self.id = case
        self.ext = f"{DATA}/{case}/external"
        self.meta = json.load(open(f"{self.ext}/case.json"))
        self.t, self.T = int(self.meta["fiscal_year"]), self.meta["T"]
        self.y0 = self.t - YEARS + 1
        self.ind = industry(self.meta.get("sic"))
        self.out = f"{OUT}/{case}"
        self.files = {f"FY{y}.txt": open(f"{tenk_dir}/{case}/FY{y}.txt", encoding="utf-8").read()
                      for y in range(self.y0, self.t + 1)}
        for p in glob.glob(f"{self.ext}/**/*", recursive=True):
            if os.path.isfile(p) and p.endswith((".txt", ".csv", ".md")) and not p.endswith("manifest.csv"):
                self.files["external/" + os.path.relpath(p, self.ext)] = open(p, encoding="utf-8").read()
        self.files["index.md"] = index_md(self.files)
        self.ctx = CONTEXT.format(T=self.T, t=self.t, y0=self.y0, marks=MARKS,
                                  tenk=", ".join(f"FY{y}.txt" for y in range(self.y0, self.t + 1)))
        self.role = ROLE.format(t=self.t)
        fi = {}
        for l in open(FIRST_IMPRESSION, encoding="utf-8"):
            r = json.loads(l)
            if r["id"] == case:
                fi = r
        self.first = fi.get("parsed") or {}
        self.first_prob = num(fi.get("prob"))
        self.steps, self.res = [], {}

    def call(self, step, body, keys, files, notes=None, tag=None):
        prompt = (self.ctx if files else "") + self.role + (NOTES.format(notes=notes) if notes else "") + body + \
            JSON_END.format(keys=keys_text(keys, n=MAX_FURTHER, t=self.t))
        name = tag or step
        cache = f"{self.out}/steps/{name}.json"
        if os.path.exists(cache):                       # resume: a step already answered is not asked again
            rec = json.load(open(cache))
            if rec.get("ok"):
                self.steps.append(rec)
                return rec["answer"]
        rec, why, js = {"step": name, "ok": False, "calls": []}, None, None
        for attempt in (1, 2):
            p = prompt if attempt == 1 else prompt + f"\n\nYour previous answer was rejected: {why}. Answer again."
            try:
                ev = cli(p, f"{self.out}/raw/{name}_{attempt}.jsonl", AGENT_FLAGS if files else OFFLINE,
                         self.files if files else None)
                v = verify(ev)
                js = extract_json(v["answer"])
                tc = tool_calls(ev)
            except Exception as ex:
                v, tc, js = {}, [], None
                why = f"call failed ({repr(ex)[:120]})"
            else:
                why = check(step, js, self.ind) if v.get("completed") else "the call did not complete"
                if why is None and step in MUST_READ and not any(n in ("Read", "Grep") for n, *_ in tc):
                    why = "you answered without reading the filings; search and read them with Grep or Read first"
            rec["calls"].append({"attempt": attempt, "cost_usd": v.get("cost_usd"), "duration_ms": v.get("duration_ms"),
                                 "num_turns": v.get("num_turns"), "n_tool_calls": len(tc), "tool_calls": tc,
                                 "served_models": v.get("served_models"), "prompt_chars": len(p), "rejected": why})
            rec["answer"] = js
            if why is None:
                rec["ok"] = True
                break
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        json.dump(rec, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        self.steps.append(rec)
        print(f"  {self.id} {name}: {'ok' if rec['ok'] else 'FAILED'}  cost {sum(c['cost_usd'] or 0 for c in rec['calls']):.2f}"
              f"  tools {sum(c['n_tool_calls'] for c in rec['calls'])}", flush=True)
        return js if isinstance(js, dict) else {}

    def indicators(self, s3, s3q):
        years = s3.get("years") or {}
        ind_years = {k: {**(v or {}), **((s3.get("industry_specific") or {}).get(k) or {})} for k, v in years.items()}
        parts = []
        try:
            parts.append("Annual figures and ratios (program; ratios as decimals):\n" + table_text(ratios(ind_years, self.ind)))
        except Exception as ex:
            parts.append(f"(annual table could not be computed: {repr(ex)[:100]})")
        try:
            qd, share = quarterly(s3q.get("quarters"), ind_years, self.t, self.ind)
            parts.append("Quarterly figures (program; Q1-Q3 from the 10-Qs, Q4 = annual minus Q1-Q3, cash flow from "
                         "operations = year to date differences):\n" + table_text(qd) + "\n" +
                         "\n".join(f"{k}: {'n/a' if v is None else f'{v:.3f}'}" for k, v in share.items()))
        except Exception as ex:
            parts.append(f"(quarterly table could not be computed: {repr(ex)[:100]})")
        if self.ind == "general":
            f, fd = fscore(ind_years, self.t)
            m, md = mscore(ind_years, self.t)
            parts.append(f"F-score (Dechow et al. 2011, model 1; 1.00 = unconditional rate, above 1.85 'substantial "
                         f"risk'): {'n/a (' + fd + ')' if f is None else f'{f:.2f} ({fd})'}")
            parts.append(f"M-score (Beneish 1999, eight variables; above -1.78 suggests manipulation): "
                         f"{'n/a (' + md + ')' if m is None else f'{m:.2f} ({md})'}")
        else:
            parts.append("F-score and M-score: not computed (both models were estimated without financial firms).")
        mad, n, band = benford(self.files[f"FY{self.t}.txt"])
        parts.append(f"Benford first-digit test on {n} numbers in the tables of the FY{self.t} annual report: "
                     f"{'n/a' if mad is None else f'MAD {mad:.4f}'} ({band}; Nigrini: < 0.006 close, < 0.012 "
                     f"acceptable, < 0.015 marginal, above nonconformity).")
        self.res.update(f=None if self.ind != "general" else f, m=None if self.ind != "general" else m, benford=mad)
        return "\n\n".join(parts)

    def run(self):
        dump = lambda **kw: json.dumps(kw, ensure_ascii=False, indent=1)
        s1 = self.call("S1", S1, S1_KEYS, True)
        s2 = self.call("S2", S2.format(y0=self.y0, t=self.t, module=MODULE[self.ind]), S2_KEYS, False,
                       dump(company_profile=s1))
        ind_fields = {"bank": BANK_FIELDS, "insurance": INSURANCE_FIELDS}.get(self.ind, [])
        s3 = self.call("S3", S3.format(y0=self.y0, t=self.t, fields=", ".join(FIELDS),
                                       ind=(f"; and, in industry_specific, these industry fields: {', '.join(ind_fields)}"
                                            if ind_fields else "")), S3_KEYS, True)
        qf = Q_FIELDS + (Q_BANK if self.ind == "bank" else [])
        s3q = self.call("S3Q", S3Q.format(t1=self.t - 1, t=self.t, fields=", ".join(qf),
                                          bank_flows=", provision for loan losses, net charge-offs" if self.ind == "bank" else "",
                                          rev_bank=" (for a bank: total interest income plus noninterest income)"
                                          if self.ind == "bank" else ""), S3Q_KEYS, True)
        tab = self.indicators(s3, s3q)
        extra = dump(segments=s3.get("segments"), changed_prior_year_figures=s3.get("changed_prior_year_figures"))
        self.res["table"] = tab
        s4 = self.call("S4", S4.format(table=tab + "\n\n" + extra), S4_KEYS, False,
                       dump(company_profile=s1, expectations=s2.get("expectations")))
        base = dump(company_profile=s1, expectations=s2.get("expectations"), comparison=s4) + \
            "\n\nFigures, ratios and indicators (computed by a program):\n" + tab + "\n" + extra
        first = dump(red_flags=self.first.get("red_flags"), reasoning=self.first.get("reasoning"),
                     probability=self.first_prob)
        s5 = self.call("S5", S5.format(t=self.t, first=first), S5_KEYS, True, base)
        hyps = [h for h in (s5.get("hypotheses") or []) if isinstance(h, dict)][:MAX_TESTS]
        tests = self.test(hyps, base)
        s7 = self.call("S7", S7.format(n=MAX_FURTHER), S7_KEYS, False,
                       base + "\n\n" + dump(risk_factors=s5.get("risk_factors"), hypotheses=hyps,
                                            revenue_rebuttal=s5.get("revenue_rebuttal"), tests=tests))
        further = [h for h in (s7.get("further_hypotheses") or []) if isinstance(h, dict)][:MAX_FURTHER]
        tests += self.test(further, base)
        flags = candidate_flags(self.ext, self.T, self.t)
        self.res["candidate_flags"] = flags
        ftext = "\n".join(f"- {f['flag']}: {f['found']}" for f in flags) or "(none found by the program)"
        s8 = self.call("S8", S8.format(flags=ftext), S8_KEYS, True,
                       base + "\n\n" + dump(risk_factors=s5.get("risk_factors"), hypotheses=hyps + further,
                                            revenue_rebuttal=s5.get("revenue_rebuttal"), tests=tests,
                                            revision={k: s7.get(k) for k in ("contradictions", "unresolved",
                                                                              "strengthened", "weakened")}))
        return s8

    def test(self, hyps, base):
        def one(h):
            proc = PROCEDURES.get(str(h.get("area")), PROCEDURES["other"])
            return self.call("S6", S6.format(hypothesis=json.dumps(h, ensure_ascii=False, indent=1), procedure=proc),
                             S6_KEYS, True, base, tag=f"S6_{h.get('id')}")
        with cf.ThreadPoolExecutor(3) as ex:
            return list(ex.map(one, hyps))


def used_files(steps):
    """Which kinds of file each step opened or searched (from the tool calls)."""
    out = {}
    for s in steps:
        kinds = Counter()
        for c in s.get("calls", []):
            for name, arg, path in c.get("tool_calls", []):
                text = f"{arg} {path}"
                for k in ("FY", "index.md", "events.md", "10q/", "8k/", "nt/", "proxy/", "letters/", "form4",
                          "8k_events", "letters.csv"):
                    if k in text:
                        kinds[k] += 1
        out[s["step"]] = dict(kinds)
    return out


def run(case, tenk_dir):
    k = Case(case, tenk_dir)
    print(f"{case}: {k.meta['company']} FY{k.t} T {k.T} industry {k.ind}; {len(k.files)} files "
          f"({sum(map(len, k.files.values())) / 1e6:.1f} M characters); first impression {k.first_prob}", flush=True)
    s8 = k.run()
    calls = [c for s in k.steps for c in s.get("calls", [])]
    sc = score(s8, k.first_prob)
    rec = {"id": case, "version": VERSION, "industry": k.ind, **sc, "prob_model": num(s8.get("prob")),
           "steps_ok": {s["step"]: s["ok"] for s in k.steps}, "n_calls": len(calls),
           "cost_usd": round(sum(c["cost_usd"] or 0 for c in calls), 2),
           "minutes_sum": round(sum(c["duration_ms"] or 0 for c in calls) / 60000, 1),
           "n_tool_calls": sum(c["n_tool_calls"] for c in calls),
           "served_models": sorted({m for c in calls for m in (c["served_models"] or [])}),
           "candidate_flags": k.res.get("candidate_flags"), "used_files": used_files(k.steps),
           "indicators_table": k.res.get("table")}
    json.dump(rec, open(f"{k.out}/result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(s8, open(f"{k.out}/s8.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({x: rec[x] for x in ("score", "E", "U", "n_anomalies", "n_triangle", "n_flags",
                                          "first_impression", "prob_model", "cost_usd", "n_calls", "minutes_sum")}))
    return rec


def batch(ids, tenk_dir, workers=2):
    """Several cases at once; a case already finished (result.json) is skipped, an unfinished one resumes."""
    todo = [c for c in ids if not os.path.exists(f"{OUT}/{c}/result.json")]
    def one(c):
        os.makedirs(f"{OUT}/{c}", exist_ok=True)
        try:
            r = run(c, tenk_dir)
            return f"{c} done: score {r['score']} E {r['E']} U {r['U']} prob_model {r['prob_model']} cost {r['cost_usd']}"
        except Exception as ex:
            return f"{c} FAILED: {repr(ex)[:200]}"
    with cf.ThreadPoolExecutor(workers) as ex:
        for line in ex.map(one, todo):
            print(line, flush=True)


def summary(ids):
    rows = []
    for c in ids:
        p = f"{OUT}/{c}/result.json"
        if os.path.exists(p):
            r = json.load(open(p))
            rows.append({k: r.get(k) for k in ("id", "industry", "score", "E", "U", "n_anomalies", "n_triangle",
                                                "n_flags", "first_impression", "prob_model", "cost_usd", "n_calls")})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("case")
    r.add_argument("--tenk-dir", required=True)
    b = sub.add_parser("batch")
    b.add_argument("ids", help="comma-separated case ids")
    b.add_argument("--tenk-dir", required=True)
    b.add_argument("--workers", type=int, default=2)
    s = sub.add_parser("show")
    s.add_argument("case")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.case, a.tenk_dir)
    elif a.cmd == "batch":
        batch(a.ids.split(","), a.tenk_dir, a.workers)
    else:
        print(json.dumps(json.load(open(f"{OUT}/{a.case}/result.json")), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
