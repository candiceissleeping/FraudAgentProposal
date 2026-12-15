# 照審計準則順序設計的 agent：流程草案

2026-12-08。第 1–4 節是單一 agent 版的草案；使用者決定改用**程式控制的分步流程（做法 B）**，實作與預先寫好的判讀方式在 `experiment/fraudus/audit_agent.py` 的說明裡。第一次試跑用 10 組配對。依據見 `reports/auditor-fraud-procedures.md`（準則原文整理與文獻查核）。

## 1. 設計原則

| 原則 | 理由 |
|---|---|
| 步驟順序照準則的結構：了解公司 → 了解治理與內控 → 分析程序 → 舞弊腦力激盪與風險因子 → 針對風險的程序 → 修正 → 整體評估 | AS 2110 的目錄順序（.07、.18、.46、.49、.59、.74），接著 AS 2401.52–.67 的回應程序、AS 2810 的整體評估 |
| 算數字之前先寫預期 | AS 2110.48 |
| 舞弊假設要具體到這家公司的哪種收入、哪個估計、哪筆交易 | AS 2110.52、.68；證管會首席會計師聲明說籠統的「收入有風險」不足以設計查法 |
| 每個假設都要寫「如果成立，年報裡會看到什麼；不成立又會看到什麼」 | 依 AS 2401.11（異常不一定是舞弊）推出的做法；也針對 FraudDebate-Agent 最大宗的誤判：把制式警語當紅旗 |
| 檢查揭露有沒有漏，不只檢查寫了什麼 | AS 2110.67；AuditFraudBench 發現模型有「omission blindness」 |
| 回顧估計要跨年比較 | AS 2401.64、AS 2810.27；這是讀五年年報的主要理由 |
| 工作底稿寫進檔案 | AS 2401.83 要求記錄；也讓我們事後能檢查 agent 有沒有真的做每一步（最簡 agent 幾乎沒算數字，這次要能查） |
| 只用一個 agent，工具和最簡 agent 相同（Read、Grep、python3） | 和最簡 agent 只差在提示裡的流程，比較時才知道差別來自流程。多 agent 分工是另一個變因，先不加 |

## 2. 做不到、所以刪掉的準則步驟

| 準則步驟 | 段落 | 為什麼刪 |
|---|---|---|
| 詢問管理階層、審計委員會、內部稽核、員工 | AS 2110.54–.58 | 沒有人可問 |
| 測試會計分錄與調整 | AS 2401.58–.62 | 年報沒有分錄 |
| 函證、盤點、突擊查核、截止測試 | AS 2401.53–.54 | 需要進入公司 |
| 讀委託書與高管雇用合約 | AS 2110.10A | 我們只有年報（10-K 與年報附件 EX-13） |
| 和同業比較 | AS 2401.85 的「和同業比起來成長過快」 | 這一版沒有同業資料（agent_ext 有，但不在這次比較裡） |

## 3. 流程

| 步驟 | 做什麼 | 準則依據 | 寫進底稿的內容 |
|---|---|---|---|
| 1. 了解公司 | 產業與競爭；收入怎麼來（產品、客戶、影響認列時點的合約條件）；資金來源與債務條款；重大投資、併購、未合併個體；最需要判斷的會計政策與估計；管理階層、債權人、分析師看重的指標，以及和酬勞或債務條款掛鉤的目標；五年間的重大變化 | AS 2110.07–.17 | 公司概況 |
| 2. 治理與內控（年報揭露的部分） | 每年的會計師、更換與意見不合；查核意見類型；內控報告與重大缺失；執行長、財務長、董事、法律顧問的更換；一人主導；訴訟與主管機關調查 | AS 2110.18–.40（部分）；AS 2401.85 的「機會」 | 治理與內控摘要 |
| 3. 寫下預期 | 只根據第 1、2 步，寫出五年間主要關係「應該」怎麼變：應收帳款、存貨、遞延收入、毛利率和收入的關係；營業現金流和淨利的關係；並寫理由 | AS 2110.48 | 預期表 |
| 4. 分析程序 | 從「第一次公布」的年報抽數字（科目沿用設計版 agent 的清單，加上部門或產品線收入）；用 python 算比率並列表；逐項和預期比，列出所有不符預期的結果，收入優先；後來年報重新表達的前一年數字，和原本公布的比 | AS 2110.46–.47；AS 2401.54；AS 2810 附錄 C | 數字表、比率表、不符預期清單 |
| 5. 舞弊腦力激盪 | 先放下「管理階層誠實」的假設，寫出這家公司的第 T 年財報可能怎麼被做假、怎麼掩蓋。一定要考慮：(a) 收入，指出哪種收入、哪類交易、怎麼做；若判斷收入舞弊不合理，寫理由；(b) 估計偏誤；(c) 關係人與重大異常交易；(d) 揭露省略或不完整；(e) 第 1–4 步指出的其他科目。每個假設寫「成立時會看到什麼、不成立時會看到什麼」 | AS 2110.52、.67–.69 | 假設清單 |
| 6. 風險因子 | 依壓力、機會、合理化三類逐項檢查，找到的引原文與年度；只要有一類就可能有舞弊風險 | AS 2110.65–.66；AS 2401.85 | 風險因子表 |
| 7. 針對假設查證 | 收入：用拆細的數字與收入認列附註檢驗。估計：每個重大估計（呆帳或放款損失準備、存貨跌價、保固、退貨、重組、減損、或有負債）比較前幾年提列與後來的實際沖銷、使用、迴轉，以及假設的變動；看估計是否一直往有利盈餘的方向走，或從一端擺到另一端。重大異常交易：找時點、規模、性質異常的交易，特別是期末附近、和關係人或未合併個體的；逐筆看是否缺乏經濟實質、過度複雜、剛好幫公司達標。揭露：依第 1–4 步，應該揭露而沒有揭露或含糊的。每個假設標記「有證據支持／沒有證據支持／無法判斷」 | AS 2401.52–.67；AS 2810.27 | 每個假設的查證結果 |
| 8. 修正 | 有證據和先前判斷矛盾，就修正假設並重做相關檢查 | AS 2110.74 | 修正紀錄 |
| 9. 整體評估 | 讀管理階層對異常的解釋，判斷是否具體且和數字一致；同時考慮無辜的解釋（經營惡化、虧損、景氣衝擊、制式警語本身都不是舞弊證據）；列出支持與反對第 T 年財報被做假的證據，給機率 | AS 2810.05–.09、.24–.28；AS 2401.11 | 結論 |

輸出格式和其他做法相同（`red_flags`、`reasoning`、`prob`），分數才能直接比較。

## 4. 提示草稿（英文，實際送給模型的文字）

`{task}`、`{fmt}`、`{files}`、`{marks}` 沿用 `experiment/fraudus/pilot.py` 現有的 TASK、FORMAT、檔案清單與原始年報的格式說明（MARKS_FULL），沒有改。

```
The annual reports (SEC Form 10-K) of a U.S.-listed company for fiscal years {y0} to {t} are files in the
current directory: {files}. Each is long (hundreds of thousands of characters; {marks}). Work with Grep, Read
and python3 (Bash tool). Do not use any other source.

{task}

Approach this the way an auditor assesses the risk of material misstatement due to fraud under the U.S.
public-company auditing standards (PCAOB AS 2110 and AS 2401), using only what is in these filings. You cannot
interview anyone, test journal entries, send confirmations or inspect documents, so every step rests on the
filings. Keep working notes in the file notes.md (write it with python3), one section per step, so that the work
can be checked afterwards. Do the steps in order; do not skip a step because an earlier one looked clean.

Step 1. Understand the company. From the business description, management's discussion and the accounting-policy
notes, write down: the industry and competitive conditions; how the company earns revenue (main products or
services, customers, and contract terms that affect when revenue is recognised); how it is financed (debt, debt
covenants, recent or planned issues of shares or debt); significant investments, acquisitions and unconsolidated
entities; the accounting policies and estimates that need the most judgement; the performance measures that
management, lenders or analysts focus on, and any targets tied to compensation or covenants; and what changed
materially over the five years.

Step 2. Governance and controls, as far as the filings show. The auditor in each year and any change of auditor
or disagreement; the type of audit opinion; reports on internal control and any material weakness; turnover of
the chief executive, chief financial officer, directors or legal counsel; domination of management by one person
or a small group; legal and regulatory proceedings.

Step 3. Expectations, before computing anything. Using only steps 1 and 2, write down how you expect the main
relationships to behave over the five years for this business: for example how receivables, inventory, deferred
revenue and gross margin should move with revenue, and how cash flow from operations should compare with net
income. Give the reason for each expectation.

Step 4. Analytical procedures. For each fiscal year, extract from the report in which the figure was first
published: revenue (and revenue by segment or product line where reported), cost of sales or gross profit,
selling/general/administrative expense, operating income, net income, cash flow from operations, capital
expenditure, accounts receivable, allowance for doubtful accounts, inventory, total current assets, total assets,
total current liabilities, total debt, shareholders' equity, and any industry-specific balance that matters for
this business (for example loan-loss allowance and non-performing loans for a bank, deferred revenue for a
software company, reserves for an insurer). Note the unit of each report. Write 'not found' rather than guessing.
With python3 compute for every year: growth of revenue, receivables and inventory; days sales outstanding;
inventory days; gross and operating margin; net income minus cash flow from operations, scaled by total assets;
allowance as a share of receivables (or of loans); leverage. Print a table. Compare each result with your
expectation from step 3 and list every unexpected result, revenue first. Where a later report repeats a
prior-year figure, compare it with the figure first published and note any change and the reason given.

Step 5. Brainstorm how fraud could have been committed here. Setting aside any belief that management is honest,
write specific hypotheses about how management of this company could have misstated the fiscal-{t} statements
and concealed it. Always consider: (a) improper revenue recognition: name which revenue streams or transactions
and how; if you judge revenue fraud implausible for this company, say why; (b) bias in accounting estimates;
(c) related-party transactions and significant unusual transactions; (d) omitted, incomplete or inaccurate
disclosures; (e) any other account that steps 1 to 4 point to. For each hypothesis, write what you would expect
to find in these filings if it were true, and what if it were false.

Step 6. Fraud risk factors. Go through incentives and pressures, opportunities, and attitudes or
rationalisations. For each factor you find, quote the passage and give the year. One of the three conditions
can be enough to indicate a fraud risk.

Step 7. Test each hypothesis against the filings.
- Revenue: test it with the disaggregated figures and the revenue-recognition notes.
- Estimates: for each significant estimate (allowances for receivables or loans, inventory reserves, warranty,
  returns, restructuring, impairment, contingencies), compare what was provided in earlier years with what
  happened later (write-offs, usage, reversals), and note changes in assumptions. Ask whether the estimates
  moved in the direction that helped earnings, or swung from one end of the reasonable range to the other.
- Significant unusual transactions: find transactions unusual in timing, size or nature, especially near the
  year end, with related parties or with unconsolidated entities. For each, ask whether it lacks economic
  substance, is overly complex, or helped the company meet a target.
- Disclosures: given steps 1 to 4, what would you expect to be disclosed that is missing or vague?
Mark each hypothesis as supported, not supported, or cannot tell, with the evidence.

Step 8. Revise. If anything you found contradicts your earlier view, revise the hypotheses and repeat the
relevant tests.

Step 9. Overall evaluation. Read management's explanations for the unexpected results and judge whether they are
specific and consistent with the numbers. Consider the innocent explanations too: business deterioration,
losses, an economic shock or risk-factor boilerplate are not evidence of fraud by themselves. Then weigh what
points towards and what points against fraudulent misstatement of the fiscal-{t} statements.

When you are done, {fmt}
```

## 5. 實驗怎麼比（草案）

- 新做法名稱暫定 `agent_audit`。同樣 60 家、同樣的原始年報（`--source full`）、同樣的模型與離線設定。
- 比較對象：單次提問 5 年（0.702）、最簡 agent（0.744）、只給公司名（0.708）。
- 判讀標準沿用原本預先寫好的規則：差距 ≥ +0.10 且信賴區間不含 0 才算「明顯領先」；差距絕對值 < 0.05 算「看不出差別」；其他只能說方向。要在跑模型之前寫進 `pilot.py` 的說明並 commit。
- 另外檢查流程有沒有照做：從 notes.md 數每個步驟有沒有內容、第 4 步有沒有算出數字表。

## 6. 已知的問題

1. **樣本是同一批 60 家。** 這份設計是從準則推出來的，但「最簡 agent 幾乎沒算數字」這個觀察來自這 60 家的結果，影響了「要留底稿」這個決定。保留的 84 家舞弊公司依規定不能動，所以沒有新樣本可驗證。
2. **檢定力有限。** 這 60 家沒有做過檢定力模擬（之前的模擬是 EDINET 的 224 份，不適用）。可以參考上一輪的信賴區間寬度（`results/fraudus/pilot_full/tables/comparisons.csv`）：最簡 agent 減單次提問是 +0.042，區間 −0.017 到 +0.090；和只給公司名比，區間寬到 ±0.10 左右。依判讀規則，要差到 +0.10 以上、而且區間不含 0，才會讀成「明顯領先」。
3. **文獻沒有證據說這樣會比較好。** 有同一模型比較的研究裡，agent 的進步都很小，通用 agent 甚至退步。
4. **花費與時間未知。** 步驟多，每家可能比設計版 agent 花更久；現在每家的時間上限是 2,400 秒，可能要放寬。應該先試跑 1 家看實際花費和時間，再決定要不要跑完 60 家。
