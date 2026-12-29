# n21 results: 21 fraud firms + 56 controls (1:3), Sonnet

Pre-registration: PREREG.md (commit 19dfc64). Main comparison: direct + agent evidence vs direct.
Rule: "better" = AUC gain of at least 0.05 AND a higher within-group count.

## Main result

| Arm | AUC (21 vs 56) | Within-group wins (fraud > own control, of 56) | Tokens |
|---|---|---|---|
| Direct (filings only) | 0.883 | 49.0 | 16.9M |
| Direct + agent evidence (signals.md + steps12.md) | 0.881 | 48.5 | 16.5M (plus agent evidence cost) |
| Agent judges (mean of 2) | 0.763 | 45.0 | 46.5M for tables + Step 1-2 + judges (6 judge calls not logged) |

Paired bootstrap (2,000 resamples of fraud firms together with their controls, seed 20261229), 95% CI of the AUC gap:
- direct+evidence minus direct: -0.003 [-0.026, +0.019]
- agent minus direct: -0.120 [-0.217, -0.033]
- direct+evidence minus agent: +0.118 [+0.032, +0.216]

Verdict by the pre-set rule: direct + agent evidence is NOT better than direct (gap -0.003, within-group 48.5 vs 49).
The 0.69 vs 0.63 seen on the earlier 20-firm sample (5 frauds) did not replicate.

## Recognition (contamination)

- Direct: named the company for 20/21 fraud firms and 46/56 controls. Edirect: 20/21 and 47/56.
- Said it used or recalled the later SEC case: direct 15 runs, edirect 13 (fraud firms only, plus m39 control in direct).
- Without the fraud groups where either arm admitted memory (7 frauds, 19 pairs left):
  AUC direct 0.782, direct+evidence 0.778, agent 0.662; within-group 14 / 13.5 / 12 of 19.
- Only m11 (ContinuityX) went unrecognized, so a clean blind subset is too small.

## Reason hit rate (account and direction match the AAER; 20 gradable frauds, m34 Phoenix "many errors" not gradable)

| Arm | Firms hit |
|---|---|
| Direct (3 reasons) | 16/20 |
| Direct + evidence (3 reasons) | 16/20 |
| Agent judges (3 issues each, hit if either judge) | 19/20 |
| Agent Step 2 hypotheses | 19/20 |

Misses: m01 ModusLink (vendor rebates kept) missed by all; direct missed m28, m55, m58 (m04 borderline counted as hit);
direct+evidence missed m04, m28, m58. The agent finds the right account more often, but its judges give low
probabilities to controls and frauds alike, so its ranking is worse.

## Run notes

- Step 1 scratch-file cross-talk in m10, m41, m44 (/tmp glob found another agent's script); guard line added for later prompts. m39 step1.json checked valid.
- Six judge outputs (m66 j2, m67 j1, m68 j1+j2, m69 j2, m71 j1) were written before a usage-limit error; kept, tokens not logged.
- Edirect prompts used the direct prompt's write rule; a few agents made harmless Bash calls (m28, m37, m39, m74), logged in outputs/notes.txt.
- Secondary label (restated controls) not used: controls were chosen with no 8-K Item 4.02 within 3 years.

Files: cases77.csv (case key with labels), scores77.csv, outputs/ (direct, edirect, judge JSONs, tokens.csv, notes.txt), analyze_n21.py.
