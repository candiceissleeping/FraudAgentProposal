# Sonnet 直接給風險分數（FY2010，一次一家）

目的：Sonnet 讀一家公司 FY2010 的 10-K，直接給 0-1 的財報舞弊風險分數。目標 100 家；目前已抽 50 家。

## 抽樣（program only，無模型呼叫）
- 母體：EDGAR full-index 2011 Q1-Q4 所有 10-K 申報者（8,619 個 CIK），種子 20261222 洗牌後依序取。
- 排除：SIC 6189（資產證券化信託）、6221（商品基金）、6770（空殼公司）、無 SIC；以及沒有原始 FY2010 10-K 者。
- FY2010 定義：Compustat 慣例（會計年度結束於 2010/06–2011/05），與 Bao et al. 2020 的 YEARA 相同。
- 抽到第 56 名時湊滿 50 家；略過的 6 家在 data/sample50_skipped.csv。
- 公司名稱是 EDGAR 現在的名稱，不一定是 2010 年的名稱。

## 10-K 文字
- 原始 10-K 主文件轉純文字；財報放在 EX-13（年報附件）的 3 家（ManpowerGroup、Teche、Bryn Mawr）已把 EX-13 接在後面。
- 文字檔在專案資料夾 experiments/sonnet_risk_fy2010/10k/（不進 git，約 17 MB）。尚未匿名化。

## 標籤
- aaer_fy2010_bao = 1：CIK 在 Bao et al. (2020) AAER_firm_year.csv 且 YEARA = 2010。50 家中 1 家（Orrstown Financial Services, CIK 826154）。
- Bao 清單有收錄截止日（清單中最晚的舞弊年度是 2015）；之後才發布、涉及 FY2010 的 AAER 要另外對照 SEC 網站。
- data/fraud2010.csv：Bao 清單中 FY2010 被標舞弊且有 FY2010 10-K 的 31 家（備用，若要另加一組已知舞弊公司）。

## AAER 對照（SEC 網站，2026-12-22）
- 抓 SEC 網站 AAER 清單（AAER-987 到 AAER-4614，共 3,362 筆），用 50 家的現名和曾用名比對被告名稱，再讀命中案件的 PDF 看舞弊年度。
- Orrstown（firm_26）：AAER-3807（2016），涉及 2010 年報與 2010-11 季報 → 標 1。
- Baxter（firm_48）：AAER-4283/4284/4285（2022），外匯交易操弄從 2009 年起，但重編只涵蓋 2017-2019；2010 年起的外匯收益共少報 $517M → 標「邊界」。
- Interface（2015 年 Q2）、Singularity/Sino-Global（2019 年後）、Information Architects（2004 年）年度不符 → 0。
- 限制：只比對公司名稱；只點名個人、沒點名公司的 AAER 會漏掉。

## Sonnet 打分（2026-12-22）
- 每家一個 Sonnet 子代理（Claude Code 的 sonnet），只讀該家 10-K 全文，回 JSON：risk、理由、是否認出公司、是否用到記憶。提示詞在 prompt.txt，不含任何標籤。
- 結果 data/scores50.csv（依分數排序）、data/results.jsonl。
- 舞弊公司 Orrstown 分數 0.12，排第 2/50；但 Sonnet 自己說記得 SEC 約 2016 年對 Orrstown 的處分 → 這個分數可能受記憶污染。Baxter（邊界）0.02，並列第 14-27。
- Token：共約 10.7M，平均每家 214k（含讀全文）。8 個子代理違規跑了無害的 shell 指令（wc/echo，只對同一檔案），記在 rule_note 欄。
- 10-K 沒有匿名化，Sonnet 50 家幾乎都認得出公司名（名字就在檔案裡）。

## 試跑：Sonnet + agent（5 家，run r50，2026-12-22）
- 5 家：Orrstown（s26，舞弊）、Baxter（s48，邊界）、Xtreme Oil & Gas（s08，直接問最高分）、Manpower（s06）、J. Alexander's（s25）。
- 資料：audit_v5 build.py 匿名化 store（FY2010 10-K、當年 10-Q、前一年 10-K）。補了 extra.json：Xtreme、J. Alexander's、Manpower 及其品牌（Right Management、Jefferson Wells、Experis、Elan、COMSYS）。
- agent：audit_v5 現有流程（表格抄數 2 次 → Step 1 → Step 2 → 法官 2 次 judge_simple --s12），法官每家給 1 個機率，取 2 次平均。
- 直接問（匿名）：同樣的檔案，一次讀完給分（prompts/<case>_direct.txt）。
- 結果 data/agent_pilot5.csv。agent：Xtreme 0.29、Orrstown 0.06、Baxter 0.06、Manpower 0.04、J. Alexander's 0.04。直接問（匿名）：Orrstown 0.15、Xtreme 0.12、Baxter 0.02、J. Alexander's 0.015、Manpower 0.01。
- Token：agent 平均每家 0.64M，直接問（匿名）0.23M（約 2.8 倍）。
- 匿名化漏洞：s26 地址（Shippensburg）與簽名人名、s08 股票代號 XTOG 未遮；直接問的子代理因此認出 Orrstown，並說記得 SEC 處分（分數可能受污染）。直接問也從業務描述認出 Baxter、Manpower、J. Alexander's。

## 30-firm run: Sonnet + agent vs direct (2026-12-23)

Firms 1-30 of `sample50_labeled.csv`. Both arms read the same pseudonymized store (audit_v5 build + `agent30/augment.py` masks for city, ticker, signers). Agent = audit_v5 tables (qtr, nonfin) + Step 1 + Step 2 + 2 `judge_simple --s12` judges, run r50; P = mean of the 2 judges. Direct = one Sonnet agent reads FY t 10-K, FY t-1 10-K and the last 3 10-Qs before the 10-K date (`agent30/direct_prompt_example.txt`). All Sonnet 5.6 subagents. Results: `data/agent_vs_direct30.csv`, tokens per call `data/tokens30.csv`.

| | Agent | Direct (anonymized) | Direct (raw 10-K, earlier run) |
|---|---|---|---|
| Orrstown (AAER-3807) rank | 12-15 of 30 (P 0.065, tie of 4) | 1 (0.22) | 2 (0.12) |
| Median score | 0.063 | 0.02 | 0.02 |
| Tokens per firm | 0.64M (6 calls) | 0.22M (1 call) | 0.21M |

- Direct arm's Orrstown score is contaminated: Sonnet recognized the firm from the head-office address and said it remembers the later SEC case. The agent arm's judges did not flag it (Step 1-2 found allowance issues but judges gave 0.06/0.07).
- Agent top 3: Massive Interactive (ex-Xtreme, 0.415), Cann American (0.40), Sylios (0.285): small shell-like firms, none with an FY2010 AAER.
- Masking still leaks: direct agents named 19 of 30 firms (headings, URLs, file names, product/subsidiary names, signature blocks). Fixed during the run: Reef (s05; agent arm saw it), volcanocorp (s29), ultralifecorp (s24), Planet (s28).
- s22 10-Qs are the subsidiary's (Wendy's/Arby's Restaurants LLC). s13 10-K date was patched (EDGAR reportDate wrong). s01 tables/steps ran before the Bioflamex mask.
- Several direct agents ran `wc -l` against the Read-only rule; one judge pair (s30) shared /tmp/j.py; outputs checked by `judge_simple check`.

## 20-firm run: 5 AAER firms + 15 matched controls (2026-12-23)

Same method as the 30-firm run (FY2010, Sonnet 5.6, agent and direct arms on the same pseudonymized store, 0-1 score per firm). Case ids f01-f20 in shuffled order (seed 202612231), so the label is not in the order.

- Fraud firms (`data/f20/fraud5.csv`): 5 drawn at random (seed 20261223) from `data/fraud2010.csv`, excluding Orrstown, one per AAER group: SMF Energy, Subaye, Assisted Living Concepts, AgFeed, ICON Income Fund Ten.
- Controls (`data/f20/controls15.csv`): for each fraud firm, 3 firms with the same 4-digit SIC that filed an FY2010 10-K in 2011, are not in the Bao et al. list or the SEC AAER respondent list (name match), nearest in log total assets (XBRL frame CY2010Q4I; SMF and Subaye assets read from 10-K text). AgFeed's SIC 0200 had only 2 candidates, so Asia Green Agriculture (SIC 0100) was added. Size gaps: SMF's controls are 3-5x smaller; Kindred is about 5x larger than Assisted Living Concepts.
- Masking (`agent30/augment.py`, extended): cover-page street, URLs, web domains, .htm file names, and every 4+-letter word of the company's current and former names (plus `\w*word\w*` for rare words); f02 extra `zix`.
- Results `data/f20/agent_vs_direct20.csv`; tokens per call `data/f20/tokens20.csv`; direct answers `data/f20/direct20.csv`.

| Fraud firm | Agent P (rank /20) | Direct (rank /20) | Direct recognized? |
|---|---|---|---|
| Subaye | 0.75 (1) | 0.32 (1) | no |
| AgFeed | 0.08 (7-8) | 0.10 (4) | yes, and remembered the SEC case |
| ICON Income Fund Ten | 0.035 (18) | 0.02 (9-14) | yes (officer names) |
| Assisted Living Concepts | 0.05 (12-14) | 0.02 (9-14) | yes, and remembered the SEC case |
| SMF Energy | 0.05 (12-14) | 0.015 (15) | yes (business description) |

- Fraud firm above its own 3 controls (ties = 0.5): agent 6 of 15, direct 9 of 15. Mean fraud rank: agent 10.5, direct 8.6 (random = 10.5).
- Only Subaye stands out in both arms. The AgFeed group's controls (Chinese agriculture firms) score as high as or higher than AgFeed in the agent arm.
- Direct arm: 15 of 20 runs named the firm despite the new masks (officer names, business descriptions, unmasked name variants and third-party names); 2 said they remembered the later SEC case (AgFeed, Assisted Living Concepts), so their direct scores are not blind.
- Tokens: agent 12.4M in total (0.62M per firm, 6 calls), direct 3.9M (0.19M per firm), about 3.2x.
- f17 has no 10-Q inside the fiscal year (direct read 10-Ks only); f05 and f19 had 2 10-Qs. Several direct agents ran `wc -l` or a no-op shell command against the Read-only rule; one step agent overwrote another's scratch file in /tmp (no output affected; outputs checked by `steps12 check` / `judge_simple check`).

### Question change: "material misstatement (error or fraud)" instead of "fraud" (2026-12-25)

Same 20 firms, same evidence (store, tables, Step 1-2 outputs unchanged). Only the scoring question changed in both arms: "materially misstated, by error or by fraud (intent does not matter), so that they would later need restatement or lead to an SEC accounting enforcement action" (`agent20/judge_material_example.txt`, `agent20/direct_material_example.txt`). Agent = 2 new judges (`judge_m_1/2.json`), direct = 20 new runs. Results `data/f20/question_change20.csv`, tokens `data/f20/tokens_question_change20.csv`.

| | Agent old | Agent new | Direct old | Direct new |
|---|---|---|---|---|
| AUC (5 fraud vs 15 controls) | 0.50 | 0.43 | 0.63 | 0.49 |
| Fraud above own controls (of 15) | 6 | 5 | 9 | 4.5 |

- Scores rose for almost every firm (agent median about 0.05 -> 0.10), controls as much as fraud firms. Top under the new question: Anhui Taiyang (control, agent 0.71 / direct 0.62), Subaye (fraud, 0.63 / 0.65), United States Oil & Gas (control, 0.575 / 0.45; its FY2009 was restated).
- Fraud ranks (agent new / direct new): Subaye 2/1, AgFeed 6/6-8, ICON Ten 12-14/11-13, SMF 18/14-16, Assisted Living Concepts 19/17-20. ICON and AgFeed moved up in the agent arm; SMF and ALC stayed at the bottom (no footprint in FY2010 filings, see `data/f20/miss_analysis.md`).
- Caveat: labels are still AAER only. Under the new question, a control that later restated (not checked) would count as a true positive, so these AUCs understate the new question if any control restated.
- Control restatement check (`data/f20/control_restatements.md`): only Anhui Taiyang (f01) restated FY2010. With label = AAER or FY2010 restated, AUC: agent 0.58 (fraud question) / 0.55 (misstatement question), direct 0.68 / 0.59. Columns `restated_fy2010`, `label_aaer_or_restate` added to `data/f20/question_change20.csv`.

### Reason hit rate and direct + agent evidence (2026-12-25)

- Reason hits on the 5 AAER firms (`data/f20/reason_hits.md`, hit = account and direction match the AAER): agent Step 2 hypotheses 4/5 firms, agent judges 2/5 (Subaye, ICON), direct 1/5 (misstatement question), direct + agent evidence 2/5.
- Direct + agent evidence (`agent20/direct_evidence_example.txt`): same direct prompt and files (fraud question), plus the agent's `signals.md` and `steps12.md`, no judge score or verdict. Column `direct_evidence` in `data/f20/question_change20.csv`. AUC 0.69 (AAER) / 0.76 (AAER or restated), vs direct alone 0.63 / 0.68 and agent 0.50 / 0.58. Fraud ranks: Subaye 1, AgFeed 5, ICON 9, ALC and SMF 10-13. Fraud above own controls 8.5/15 (direct alone 9). Tokens 3.9M (0.20M per firm). f13's run reported seeing outside context about ICON (not blind); f10 and f12 runs recalled the SEC cases. f10 store still has the "are" mask bug (same file as the direct-alone run).
