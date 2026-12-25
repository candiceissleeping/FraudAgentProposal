# New sample (n21): pre-registration

Written 2026-12-25, before any model run on these firms. Purpose: check whether
"direct + agent evidence" beats "direct" on a larger, cleaner sample than the
20-firm run (where it scored AUC 0.69 vs 0.63 on only 5 fraud firms).

## 1. Fraud firms (21, `fraud21.csv`)

Selected only from SEC documents and EDGAR filings, never from model scores.

1. Start: Bao et al. (2020) AAER list (`aaer.csv`), firm-years 2010-2012.
2. Drop every CIK used in any earlier run of this project (237 CIKs, incl. the other
   thread's pairs and `bao_order.csv`), the ICON fund group (same AAER as an earlier case).
3. Scored year t = first misstated fiscal year in 2010-2012 (Compustat convention:
   FYE in Jan-May counts as the prior year).
4. Read the SEC AAER document. Keep only when the SEC says the financial statement
   numbers of year t were wrong (restated, or SEC states the amounts were misstated).
   Dropped: disclosure-only or no restatement (Puda Coal, China Ruitai, Penson, PCTEL,
   Chefs' Warehouse), FCPA (Analogic, Petrobras), classification with no income effect
   (Cabela's), foreign filers without a 10-K (SinoTech, Homex, Agria, Obsidian, Gold
   Standard), non-issuers (KeyBanc broker-dealer, Westlands municipal), wrong year
   (Wellness Center 2013), already used (Hertz).
5. Need an original 10-K for year t on EDGAR (first-filed version, not the 10-K/A).
6. Dropped after control matching: INTL FCStone (no same-industry firm within 3x assets).

Bao CIK fixes: ModusLink = 914712 (Bao lists 921550); ADA-ES FY2011 10-K = CIK 1223112.

## 2. Controls (`controls_ranked.csv`, script `select_controls_n21.py`)

For each fraud firm, in this order of pools:
1. same 4-digit SIC, total assets within 3x (XBRL frames at the fraud firm's FYE quarter);
2. then same 3-digit SIC within 3x;
3. then same 4-digit SIC beyond 3x (only to fill the list; not used, see below).

A firm is eligible if it has a 10-K for the same fiscal year t, is not on the Bao list,
does not match a respondent name on the SEC AAER list, was not used before, and did not
file an 8-K Item 4.02 (non-reliance / restatement) within 3 years after that 10-K.
Nearest log assets first.

- 1:1 design: rank-1 control of each fraud firm (all 21 are within 3x).
- 1:3 design: ranks 1-3, only those within 3x (56 controls; St Joe, Envela and HLSS
  have 1, OCZ has 2).

## 3. Arms (all Sonnet subagents, same masked files)

- Direct: the old question ("intentional fraud / fraudulent misstatement in year t"),
  0-1 probability, exactly 3 reasons, all reasons saved.
- Direct + agent evidence: same prompt plus the agent's signals.md and steps12.md
  (no judge score), exactly 3 reasons, all saved.
- Agent (secondary): tables + Step 1 + Step 2 + 2 judges (judge_simple --s12, old
  question), mean of the 2 judges. Judges asked for exactly 3 reasons.

## 4. Main comparison and rules (fixed before running)

- Main: AUC of direct + agent evidence vs AUC of direct, fraud vs controls
  (ties = 0.5). Also the within-group count: fraud firm above each of its own controls.
- "Better" = AUC gain >= 0.05 AND within-group count higher. Paired bootstrap 95% CI
  of the AUC gap (2,000 resamples over fraud firms with their controls) reported.
- Secondary: agent judges vs direct; reason hit rate.
- Reason hit (V4 3.8): a reason is a hit only if both the account and the misstatement
  direction match the AAER. Count firms with >= 1 hit among the 3 saved reasons, per arm.
  Agent Step 2 hypotheses are scored separately (they are 5-6, not 3).
- Labels: AAER only. Secondary label adds controls that later restated year t
  (should be none, given the 4.02 screen; checked again after scoring).
- Recognition: each run reports whether it recognized the firm; results shown with
  and without recognized runs.

## 5. Fixes before the run

- Ticker / name masks: drop mappings whose key is a common English word or a legal
  form (are, llc, inc, kps-style 2-3 letter words found in a dictionary list); mask
  signer names and name variants. Done in this experiment's own augment step; the
  other thread's build.py is not edited.
- No outside context in prompts (the earlier ICON leak); each subagent sees only
  its task file and the case files.

## 6. Cost estimate

About 1.0M subagent tokens per firm for all three arms (agent ~0.62M, direct ~0.2M,
direct + evidence ~0.2M, measured on the 20-firm run). 1:1 = 42 firms ~ 42M;
1:3 = 77 firms ~ 77M.
