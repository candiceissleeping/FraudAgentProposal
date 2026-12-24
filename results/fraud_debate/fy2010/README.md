# FraudDebate replication, unpaired FY2010 sample

User request (2026-12-24): compare direct LLM, her agent and FraudDebate on a sample where fraud firms sit among ordinary firms
(closer to the paper's setting than matched pairs).

## Sample
The 50 FY2010 firms already scored by the direct and agent arms (`experiments/sonnet_risk_fy2010`): random30 (s01-s30, 1 fraud: Orrstown)
plus f20 (5 fraud + 15 same-industry controls). Labels 6 fraud. 47 firms have FraudDebate inputs (f07, s12, s13 have neither a Bao-panel
row nor an EDGAR-CORPUS MD&A, so not run). Main set = random30 + 5 fraud cases (no matched controls) = 33 firms with all three arms.

## FraudDebate pieces (`experiment/fraud_debate/fy2010.py`, `fy2010_fuse.py`)
- Quant XGBoost trained FY1999-2005, calibrated 2006-08, scored FY2010. Panel AUC on all FY2010 Bao firms 0.691 (n=5389, 26 fraud).
  Covers 22 of our firms (3 fraud: AgFeed, SMF, ALC); Subaye, ICON Ten, Orrstown are not in the Bao panel.
- Narrative head (LM tone + novelty + SVD): FY2010 corpus AUC 0.671 (n=7909, 29 fraud). Covers 46 of our firms.
- Two Sonnet executors per firm (94 calls, ~49k tokens each, ~4.6M total), names masked. All stopped after round 1 (max gap 0.005).
- Fusion as in pair run: equal-weight logits of available parts minus 0.5 x contradiction (untrained).

## Results (AUC, ties = half)
| set | n (fraud) | direct | her agent | FraudDebate fused | debate only | narrative | quant |
|---|---|---|---|---|---|---|---|
| main | 33 (6) | 0.731 | 0.472 | 0.475 | 0.457 | 0.590 | 0.278 (15 firms, 3 fraud) |
| all 47 | 47 (6) | 0.722 | 0.494 | 0.520 | 0.488 | 0.621 | 0.351 |
| main without SMF | 32 (5) | 0.800 | 0.504 | 0.526 | 0.511 | 0.569 | |

Fraud-firm ranks in main set (direct / agent / fused): Orrstown 2 / 14-17 / 18; Subaye 1 / 1 / 9; AgFeed 4 / 11 / 10;
SMF 22-23 / 21-25 / 26; ALC 14-21 / 21-25 / 32; ICON Ten 14-21 / 35 / 11.

## Caveats
- Only 6 fraud firms: one firm moving changes AUC by ~0.03-0.05.
- Direct arm recognized 5 of 6 fraud firms (all but Subaye) from the 10-K; its lead is partly memory. FraudDebate executors saw only
  masked packets; 4 self-reported recognition (s02, s18, s24, f14), none fraud.
- SMF fraud begins June 2010, the last month of the scored year.
- The 3 quant-covered fraud firms all score low on the quant model, so its AUC on this small set is far below its panel AUC.
