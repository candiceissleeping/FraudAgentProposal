# x28: cross-document agent, exploratory pilot (written before any run, 2026-12-29)

User asked (12/29): try the most recommended new agent method on about 30 firms.
Method: agent reads documents the direct prompt does not (8-K and press releases of the judged year,
SEC comment letters and responses, amended and late filings, proxy statements, insider trading summary),
all filed on or before the 10-K filing date and pseudonymized (existing audit_v5 stores). Three reader agents
(r1 8-K, r2 SEC letters/amendments, r3 proxy/insiders) write findings that link each document to the 10-K.
Two judges per firm read signals.md + steps12.md (from the n21 run) + the three reader outputs and give the
same fraud-probability question as the direct arm. Score = mean of the 2 judges.

Sample (chosen to reduce memory contamination): the 7 n21 fraud firms where neither direct arm said it used
memory of the later SEC case (m04, m11, m16, m28, m29, m34, m55) plus all their n21 controls = 26 firms, 19 pairs.

Comparison (same firms, existing n21 scores): x28 judges vs direct, direct+evidence, old agent judges.
Rule (same as n21): "better" = AUC gain >= 0.05 over direct AND more within-group wins. With 7 frauds this is a
pilot; report the bootstrap CI and treat any result as a signal for a larger run, not a conclusion.
Also report: recognition/memory flags, reason hits against the AAER (account + direction), tokens.
