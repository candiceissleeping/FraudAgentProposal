# p31 results: direct + industry peer table (77 firms, 21 frauds)

Design: PREREG.md (commit a9fb639). Same direct prompt and files as n21, plus a table of 5 unnamed peers
(median / low / high of ratios, SEC XBRL). One Sonnet call per firm.

## Main result (all 77)

| Arm | AUC | Within-group wins (of 56) |
|---|---|---|
| Direct | 0.883 | 49.0 |
| Direct + agent evidence | 0.881 | 48.5 |
| Old agent judges | 0.763 | 45.0 |
| **Direct + peer table** | **0.872** | **46.0** |

Peer - direct: -0.011 [-0.082, +0.043]; peer - agent: +0.110 [+0.004, +0.223] (paired bootstrap over fraud groups,
2,000, seed 20261231). By the pre-set rule (>= +0.05 AUC AND more within-group wins) the peer table is **not better**.

## Subsets

- 26 low-memory firms (x28 sample, 7 frauds): peer 0.827 vs direct 0.782 (+0.045 [-0.092, +0.136]); wins 13.5 vs 14 of 19.
  Below the +0.05 bar, fewer wins, CI wide.
- Excluding groups whose peer-arm fraud run admitted memory (8 frauds, 32 firms): peer 0.729 vs direct 0.786.

## What changed

The peer table mostly moved scores of already-high firms (m02 0.12 -> 0.22, m15 0.22 -> 0.33, m76 0.13 -> 0.22, m29 0.08 -> 0.12)
and lowered some (m30 0.15 -> 0.09, m42 0.15 -> 0.07, m04 0.04 -> 0.03). Controls also moved; ranking barely changed.
Judges cited peer medians often (receivables/revenue, accruals, gross margin), but unusual-vs-peers appears in controls too.

## Contamination

Peer runs named 19/21 frauds and 42/56 controls (more than direct's 20/46 naming, since masking leaks product names).
13 fraud runs admitted memory of later events: m02 m13 m14 m15 m17 m29 m33 m34 m58 m63 m68 m71 m76 (no control runs did).

## Cost

16.5M Sonnet subagent tokens (about 0.21M per firm), about the same as direct (16.9M).

## Limits

Small FY2010 peers often lack prior-year XBRL, so growth rows are missing for some groups (n03, n06, n08, n16, n21).
8 of 21 groups needed SIC2 peers. Process breaches (no-op echo, wc, two greps that touched unlisted older 10-Qs) are
in outputs/notes.txt.
