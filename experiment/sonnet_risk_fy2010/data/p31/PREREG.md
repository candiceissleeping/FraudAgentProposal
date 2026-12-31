# p31 pre-registration: industry peer comparison (77 firms)

User request 2026-12-31: try both remaining methods one at a time, peer comparison first; she chose all 77 n21 firms.

Arm "peer": the n21 direct prompt (same files, same question, same rules) plus one extra file, a table of
5 unnamed industry peers (median / low / high of ratios for the same fiscal year, from SEC XBRL companyfacts).

Peers (peers.py): per n21 fraud group, same SIC4 within 3x total assets of the fraud firm, then SIC3, then (if fewer than 8
candidates) SIC2 within 3x, then SIC4/SIC3 beyond 3x; nearest size first; excluded: the 77 sample firms, Bao and SEC AAER
name matches, any 8-K Item 4.02 within 3 years after the peer's 10-K. The same 5 peers serve the fraud firm and its 3 controls.
Ratios (ratios.py): revenue, receivables, inventory growth; receivables/revenue; gross margin and change; ROA; accruals/assets;
CFO/net income; banks: loan growth, allowance/loans and change, provision/loans; total assets. Original (earliest filed) values.

Known limits: many small FY2010 peers have no prior-year XBRL, so growth rows are missing for some groups (n06, n08, n03, n16, n21).
Peer reports may be filed up to a few months after the judged 10-K (peer figures only; nothing about the judged firm).

Comparison: peer vs existing n21 direct scores on the same 77 firms. Rule (same as n21): "better" = AUC gain >= 0.05 over
direct AND more within-group wins (of 56). Also reported: paired bootstrap CI over fraud groups (2,000, seed 20261231),
the 7 non-memory groups (26 firms), recognition / memory flags, tokens.
