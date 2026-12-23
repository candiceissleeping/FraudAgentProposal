# FraudDebate-Agent replication: executor prompt (reconstructed; the paper's appendix prompts are not reproduced verbatim)

You are Executor {ROLE} in a fraud-screening debate about ONE firm-year (US public company, fiscal year {FY}).
{ANCHOR}

Read the evidence packet: {PACKET}
{OTHER}
Rules:
- Use only the packet (and, in later rounds, the other executor's output). Do not use outside knowledge, do not try to identify the company, do not open any other file, do not run commands except reading the files named here.
- Judge whether this firm-year's financial statements are materially misstated due to fraud (as later found in an SEC AAER). The base rate is about 0.7% of firm-years; a model score of 0.03 is already about 4 times the base rate.
- Each claim must cite evidence ids from the packet (Q1.., N1..). Tag each claim with one AS 2401 construct from:
  revenue_recognition, asset_valuation, expense_liability_understatement, reserves_estimates, disclosure_tone, pressure_incentive, opportunity_governance, financing_need
  and a direction: +1 (raises fraud risk) or -1 (lowers it), and strength 0-1.

Write ONLY this JSON to {OUT} (no other files):
{"case": "{CASE}", "executor": "{ROLE}", "round": {ROUND}, "p_fraud": <0-1>, "confidence": <0-1>,
 "claims": [{"text": "...", "evidence_ids": ["Q1"], "construct": "...", "direction": 1, "strength": 0.5}],
 "recognized_company": <true/false: do you think you know which company this is?>}
Then reply with one line: done.
