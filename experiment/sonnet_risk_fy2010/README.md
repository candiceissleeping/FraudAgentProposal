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
