# x28 results: cross-document agent pilot (26 firms, 7 frauds)

Design: see PREREG.md (commit 03ab734). Three Sonnet reader agents per firm read documents the
direct prompt cannot fit (r1: 8-K / press releases vs 10-K and 10-Qs; r2: SEC comment letters,
amendments, NT filings; r3: last 2 proxies + Form 4 summary). Two Sonnet judges per firm read the
n21 agent tables (signals.md, steps12.md), the three reader outputs and the 10-K, and answer the
same fraud question as the direct arm. Score = mean of the 2 judges. All documents filed on or
before the 10-K date, pseudonymized store.

Sample: the 7 n21 fraud firms whose direct run did not admit memory of the SEC case
(m04, m11, m16, m28, m29, m34, m55) and all their n21 controls (19). Other arms are the existing
n21 scores on the same firms.

## Main result

| Arm | AUC | Within-group wins (of 19) |
|---|---|---|
| Direct (10-K only) | 0.782 | 14.0 |
| Direct + agent evidence | 0.778 | 13.5 |
| Old agent judges | 0.662 | 12.0 |
| **x28 cross-document agent** | **0.729** | **13.0** |

Gaps (paired bootstrap over fraud groups, 2,000 resamples, seed 20261229):
- x28 - direct: -0.053 [-0.139, +0.015]
- x28 - direct+evidence: -0.049 [-0.136, +0.017]
- x28 - old agent: +0.068 [-0.054, +0.235]

By the pre-set rule (AUC gain >= 0.05 over direct AND more within-group wins) x28 is **not better**
than direct. It beats the old agent judges by 0.07 but the CI includes 0. Pilot with 7 frauds only.

Per group (fraud marked *): see analyze_x28.py output; scores26.csv.
- Fraud ranked first in its group by x28: m11 (0.275), m29 (0.085), m55 (0.070), m16 (0.045), m34 (0.030).
- Ranked last in its group: m04 ADA-ES (0.035, below all 3 controls), m28 Jack Henry (0.013).
- Direct also put m04 and m28 low (m04 0.04 below 2 controls; m28 0.015 last); direct's extra win is m04 vs m60.
- Scores are compressed: most firms 0.01-0.05; the two judges agree closely (mean |xj1-xj2| = 0.010).

## Reason hits (account and direction match the AAER; m34 "many errors" not gradable)

x28 (either judge): clear hits 3/6 (m16 allowance understated, m11 upfront revenue / receivables,
m29 inventory). Borderline 2: m55 Ixia (revenue timing found, but judges read the error as revenue
deferred too long, opposite direction); m04 ADA-ES (JV-related equity classification and
"estimate-heavy revenue", not early contract revenue). Miss: m28 (capitalized software, not
software revenue / VSOE).
For comparison on the same 6: direct 4/6 (m04 borderline counted), old agent judges 6/6.

## Cross-document findings

The readers found real cross-document items (e.g., m11: an 8-K disclosed a cancellation right
that the 10-K dropped; m55: ~$19M officer sales between the earnings release and the NT 10-K;
m37 control: a $25M loan to an unnamed borrower repaid just before filing), but such items appear
in controls as often as in frauds, so they do not separate the groups.

## Contamination

Judges named the company in 5/7 frauds and 7/19 controls (names left in unmasked product /
acquisition words). Two judges said they recalled later events (m29 DGSE xj2: later SEC action;
m55 Ixia xj1: later restatement); m16 and m04 judges noted faint memories but said they set them
aside. Excluding is not attempted with 7 frauds.

## Cost (Sonnet subagent tokens)

Readers 16.6M (78 calls), judges 3.6M (52 calls): 20.2M, about 0.78M per firm on top of the n21
agent pipeline. Direct is about 0.22M per firm.

## Process notes

Grep was not available in subagents; many readers ran read-only ls / wc inside the store, a few
used Bash grep/sed and heredoc writes (logged in outputs/notes.txt). Several long documents were
read only in part. m45 and m56 had no r2 documents (empty findings).
