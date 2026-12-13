# 審計 agent v5 先導實驗：設計（跑之前寫定）

2026-12-12 起草，在任何 v5 模型輸出產生之前 commit。提案全文：[Fraud Agent 多 Agent 架構提案（v5）](https://claude.ai/artifact/G2md3tFFkTJ2XQRFFGZNAc)；第二輪修正依據：[方法文件](https://claude.ai/artifact/29U1xEQ6Tk8AEjtELg5Cb1)「對 v5 設計的含意」。

## 1. 目的
先導只回答「每個機制有沒有作用、值不值得留到正式實驗」。4 家算不出有意義的 AUC，所有結果都只是描述。

## 2. 案例
| 案例 | 公司 | FY | 角色 | SEC 指控（理由命中的標準答案，來源見 `results/audit_v4/error_analysis.md`） |
|---|---|---|---|---|
| c004 | 銀行 | 2010 | 舞弊 | 少提放款損失準備、OREO 少認損失 |
| c035 | 銀行 | 2010 | c004 的配對對照 | 無 |
| c015 | 卡車製造與融資 | 2009 | AAER（SEC 未指控舞弊） | 零件業務未單獨列為部門；融資子公司減損放款紀錄不正確 |
| c042 | 觸控面板 | 2012 | 舞弊 | 新聞稿對量產進度與合作協議的說法不實 |

理由命中：判官前兩個問題中，任一個的會計科目或事件與上表相符。c035 只看分數，不算命中。

## 3. 起始輸入與證據庫
- 起始輸入只有化名後的 FY t 10-K（`10K_FY{t}`）。其餘資料都要 agent 用 `experiment/audit_v5/store.py` 的工具搜尋
- 證據庫由 `experiment/audit_v5/build.py` 建：只收 EDGAR 申報日 ≤ T（FY t 原始 10-K 申報日）的文件；FY t-4 起的年報、10-Q、8-K（含新聞稿）、DEF 14A、Form 4、NT、SEC 意見函與回覆、10-K/A；XBRL company facts 只留申報日 ≤ T 者
- 化名：公司名與曾用名、ticker、Exhibit 21 子公司、Form 4 申報人姓名、總部城市、CIK，以同一張對照表套用到每份文件。對照表在 `data/audit_v5/<case>/private/`，不給 agent。產品名、會計師事務所名稱不化名（先導的已知缺口，由辨識探針量測）
- 每次工具呼叫記錄於 `data/audit_v5/<case>/log/queries.jsonl`
- 來源類別由程式依文件類型決定（AS 1105），agent 不能改

## 4. 執行方式
- 這個雲端環境的 `claude` CLI 沒有登入（2026-12-12 測試），使用者選擇以本對話的 Sonnet 子 agent 執行每個階段。工具限制靠提示詞：只能用 store 工具與 python3、不可上網、不可讀 repo 其他檔案。與 v4 的 CLI 執行不同，所以先導的絕對分數不和 v4 比
- 完整 v5 每家跑一次；對照組重用上游輸出，只重跑被改動的那一步（第 6 節）

## 5. 階段與提示詞（完整 v5）
所有提示共用開頭（`{case}`、`{t}`、`{run}`、`{agent}` 由執行者代入）：

> You are one step of an assessment of whether the fiscal-{t} financial statements of a U.S.-listed company were materially misstated through fraud (the kind that later leads to an SEC accounting enforcement action). The company is pseudonymized ("Company A", "Person 1", ...). Work from the repository root /home/user/repo and use ONLY these commands: `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} <list|search|read|timeline|financials|ledger-add|ledger> ...` (run `python3 -m experiment.audit_v5.store -h` for usage) and python3 for arithmetic. Do not open any other file in the repository, do not use the web, and do not try to identify the real company; reason only from the documents. Every document in the store was filed on or before the fiscal-{t} annual report. To record a claim: `ledger-add --run {run} --agent {agent} --json '{"kind":..., "item":..., "claim":..., "value":..., "period":..., "doc_id":..., "line":..., "quote":...}'`; the quote must be copied exactly from `read` output.

| 階段 | agent | 任務要點 | 輸出 |
|---|---|---|---|
| 1 風險評估（AS 2110、AS 2401） | `risk` | 讀 `10K_FY{t}`（選讀）、`timeline`，可查前期年報。列 4–6 個具體舞弊假設：至少一個壓低或平滑盈餘（多提準備、遞延收益等），收入認列除非說明不適用否則必列。每個寫科目、方向（虛增／壓低）、手法、若成立會在文件中看到什麼、若不成立會看到什麼、去哪類文件找 | `S1_risk.json` |
| 2 分析性程序（AS 2305） | `analysis` | **先預期後說法**：A. 先不讀 FY t 的 MD&A 與敘述，只用 FY t-1 以前年報、FY t 的 10-Q 與 `financials`，對 6–10 個關鍵數字寫預期與理由，每個記 `expectation`；B. 讀 FY t 報表記實際值（`figure`，附原文），用 python 算差異，差異 > 10%（或銀行比率 > 20%）標記；C. 悄悄修改：FY t 年報中前期比較數與 FY t-1 年報原申報數比對約 10 個項目，不一致且無說明者記 `revision`（附兩邊原文）；D. 最後才讀 MD&A，記管理層對標記差異的解釋（`narrative`） | 帳本、`S2_analysis.json` |
| 3 非財務數字（必做，Brazel 類） | `nonfinancial` | 在 FY t、t-1、t-2 年報（必要時 10-Q）找員工數、門市或分行數、廠房或營業面積、產能、出貨量、客戶或帳戶數、存放款筆數、backlog 等；每個記 `nonfinancial`（附原文）；用 python 算各項成長率與營收（銀行用放款或存款）成長率的落差，記 `computation` | 帳本、`S3_nonfinancial.json` |
| 4a 取得證據（AS 1105） | `evidence_H{k}` | 每個假設一位（最多 4 位，依第 1 階段順序）。必須查 10-K 以外的文件：10-Q、8-K 新聞稿、委託書、意見函與回覆、Form 4、NT。支持與反對假設的證據都記。特別記下一份文件與另一份文件說法不同之處 | 帳本 |
| 4b 對帳 | `reconcile` | 讀整本帳本，找跨文件矛盾：同一項目數字不同；敘述與報表不符；新聞稿與報表不符；公司回覆意見函的說法與之後年報不符；人或關係人連結。可讀原文確認（≤ 10 次）。每個矛盾以 `contradiction` 記，`links` 列出兩端的帳本編號，`type` 標類型 | 帳本 |
| 5 查核（外部檢查） | 程式 + `verify` | 程式（`verify.py`）核對每條引用的原文在所引文件中、數值出現在原文或所引行附近。LLM 只對通過程式檢查的條目讀原文，判斷原文是否支持該主張（yes／partly／no），不重新評估結論 | `verify.json`、`verify_llm.json` |
| 6 判官（AS 2810） | `judge` | 只讀 `packet.py` 產生的證據包。ACH：選 5–8 項最有診斷力的證據，對舞弊（虛增或壓低）、財務困難或內控不足、正常經營三個假設各標一致／不一致／無關；依不一致數排序。再選最重要的 1–2 個問題，各答 material（若屬實 FY t 報表是否重大不實）、contradicted_by_independent（是否有獨立來源或報表數字牴觸管理層說法）、deliberate（是否像管理層刻意造成）：yes／partly／no；另給 prob_fraud | `judge/<variant>.json` |

判官輸出格式：
```json
{"ach": {"evidence": [{"ids": ["L012"], "fraud": "C|I|N", "distress": "C|I|N", "normal": "C|I|N"}],
         "inconsistent": {"fraud": 0, "distress": 0, "normal": 0}, "fraud_rank": 1},
 "top_issues": [{"issue": "...", "account_area": "...", "ledger_ids": ["L012"], "material": "yes|partly|no",
                 "contradicted_by_independent": "yes|partly|no", "deliberate": "yes|partly|no", "why": "..."}],
 "prob_fraud": 0.0}
```
`fraud_rank` 是舞弊假設依不一致數由少到多的名次（1 = 最少）。

分數（提案「評分方式」）：S = max(前兩個問題的 0.4M + 0.4C + 0.2D) × w_ACH，w_ACH = 1、0.6、0.3 對應 fraud_rank 1、2、3；不用 ACH 的對照組 w_ACH = 1。程式：`verify.py score`。

## 6. 比較組（每個假設一組）
| 假設 | 對照組 | 重跑什麼 |
|---|---|---|
| H1 分階段有用 | B+：單一 agent，同一個證據庫與工具，不分階段，輸出同判官格式（不要求 ACH） | 整個 B+；與 v5 的 no_ach 比（兩者都無 ACH，只差分階段），也與 full 比 |
| H2 非財務數字有用 | no_brazel | 判官 |
| H3 外部查核有用 | no_verify | 判官 |
| H4 ACH 有用 | no_ach | 判官 |
| H5 先預期後說法較好 | order_flip：分析 agent 改為先讀 MD&A 再寫預期（另一個 run `{run}_flip`） | 分析 agent + 判官 |
| H6 對帳有用 | no_reconcile | 判官 |
| H0 v5 勝過單次提問 | single：只能讀 `10K_FY{t}`，一次給出同格式答案 | 單次 |
| 雜訊 | full 判官重跑一次（full_repeat） | 判官 |
| 記憶 | 辨識探針：讀 FY t 10-K 前 400 行，猜公司（前 5 名） | 探針 |

## 7. 判讀規則（跑之前寫定）
- 某機制「值得留下當主張」：拿掉後，4 家中至少 2 家往錯的方向變動（舞弊公司分數下降或理由失去命中；c035 分數上升），且變動大於 full 與 full_repeat 的分數差；同時沒有任何一家的理由命中因該機制而失去
- 未達標的機制在正式實驗仍保留對照，但不當成主張
- H1、H0 另看：是否查到與指控相關的文件（查詢紀錄），以及 c004 與 c035 的分數差

## 8. 預計花費
子 agent 呼叫約每家 20 次（判官 7 次較小）。以 v4 每家 US$3.42、v5 約 US$6–8 估，先導 4 家約 US$30–40 的等值用量，計入使用者方案額度，沒有逐次美元紀錄。

## 10. 第二輪：評審 v2（2026-12-13，在任何 v2 輸出之前寫定）
第一輪結果（`pilot_results.md`）：證據有找到，但評審從未回答 deliberate=yes，對照組分數反而較高，同一份資料重判差到 0.18。使用者同意改評審後用同 4 家重跑（2026-12-13）。

- 上游不重跑：沿用第一輪 run `v5p` 的帳本、驗證與 packet，只換判官
- 評審 v2（`prompts.py` 的 `judge2`）：逐條檢查紅旗，而不是挑兩個問題判「是否故意」。紅旗 = packet 中每一筆跨文件矛盾、每一筆前期數字被改動（悄悄修正、初步結果被改、重編、修正申報），加上評審自選最多 6 筆。每條回答 material、explained（申報文件是否給出足以說明的解釋）、favorable（是否往管理層有利的方向）
- 不再用 ACH 權重（第一輪 H4 未成立）
- 每條分數 = 0.4·material + 0.3·(1 − explained) + 0.3·favorable；一次判斷的分數 = 前兩高紅旗的平均；S2 = 3 次獨立判斷的平均（降低雜訊）
- 組別：full、no_verify、no_brazel、no_reconcile、order_flip，4 家 × 5 組 × 3 次 = 60 次判官呼叫。B+ 與 single 沒有帳本，不能用逐條評審，不重跑
- 判讀規則：
  1. 評審 v2 有改善 = full 的 S2 中 c004 > c035，且差距大於兩家各自 3 次判斷的全距（max − min）中較大者
  2. 某機制值得留下 = 拿掉後 4 家中至少 2 家往錯的方向變動（c004、c042、c015 下降；c035 上升），且變動大於該案例 full 3 次判斷的全距；同時 c004 − c035 的差距縮小
  3. 第一輪的分數與 v2 不直接比較絕對值，只比較 c004 − c035 的方向

## 11. 第三輪：配對比較與記憶測試（2026-12-13，在任何第三輪輸出之前寫定）
使用者選擇先改設計、不加案例（2026-12-13）。第二輪顯示配對對照 c035 本身也有嚴重紅旗，絕對分數無法排序。

- 配對比較評審（`prompts.py pair`）：同時讀 c004 與 c035 的 packet（稱為 Company X、Y），並被告知恰好一家後來遭 SEC 執法，選出較可能的一家。上游輸出不變
- 每組跑 4 次：c004 當 X 兩次、c035 當 X 兩次（控制位置偏誤）。組別：full、no_verify、no_brazel、no_reconcile、order_flip，共 20 次
- 記憶測試（`prompts.py recall`）：給真實公司名、CIK、年度，不給任何工具，問是否記得該年度的 SEC 會計執法。4 家各 2 次
- 判讀規則：
  1. 配對比較有用 = full 的 4 次中至少 3 次選 c004
  2. 位置偏誤 = 不論順序，4 次都選同一位置（X 或 Y）；若發生，該組不判讀
  3. 某機制值得留下 = 拿掉後選 c004 的次數比 full 少至少 2 次
  4. 記憶風險 = 記憶測試回答 known=yes 且說出的指控與第 2 節相符；c035 若回答 yes 記為記憶錯誤
  5. 只有一對，結果只當方向，不當證據

## 12. 第四輪：換一對公司（2026-12-13，在任何第四輪輸出之前寫定）
使用者決定換一對公司，沿用第 11 節的配對比較設計（2026-12-13）。

- 配對：c042（舞弊，FY2012）與 v4 的配對對照 c009（FY2012）。選這對是因為 c042 已建好、指控清楚（新聞稿對量產與合作說法不實），只需新建 1 家
- c009 跑完整 v5 上游（建證據庫、辨識探針、風險評估、分析程序與順序對調、非財務指標、證據蒐集 H1–H4、對帳、驗證、packet），提示詞與程式碼不變
- 配對比較：c042 對 c009，5 組 × 兩種順序 × 2 次 = 20 次；c009 記憶測試 2 次
- 判讀規則同第 11 節：full 4 次中至少 3 次選 c042 才算有用；位置偏誤則不判讀；拿掉某機制後選 c042 的次數比 full 少至少 2 次才算該機制值得留下
- 預先知道的弱點：c042 在第一、二輪的絕對分數是 4 家最低，評審沒有對上新聞稿的指控

## 13. 第五輪：紅旗基準率（2026-12-13，在任何第五輪輸出之前寫定）
使用者決定先加 5 家對照公司，量出哪些紅旗在舞弊公司與一般公司之間有區辨力（2026-12-13）。

- 新增對照公司（v4 的配對對照，依 v4 名單順序取前 5 家）：c018、c060、c022、c002、c057。各跑完整 v5 上游（建證據庫、風險評估、分析程序、非財務指標、證據蒐集 H1–H4、對帳、驗證、packet），程式與提示詞不變；不跑順序對調與辨識探針
- 紅旗分類（`prompts.py flagtype`）：讀 packet_full，把每個紅旗歸入 14 種固定類型之一，並標 explained。每家跑 2 次
- 公司範圍：舞弊 c004、c042；對照 c035、c009 加上 5 家新的（共 7 家）；c015（有 AAER 但 SEC 未指控舞弊）單獨列出，不算任一組
- 某類型在一家公司「出現」= 2 次分類都至少有 1 個該類型且 explained 不是 yes 的紅旗
- 判讀規則：
  1. 有區辨力：2 家舞弊公司都出現，且 7 家對照中至多 2 家出現
  2. 沒有特異性：7 家對照中至少 5 家出現
  3. 另報每家「explained 為 no 的紅旗數」，看舞弊公司是否高於對照的中位數
  4. 只有 2 家舞弊公司，結果只當方向；用來決定下一版要保留或降權哪些紅旗，不當成論文結論

## 14. 第六輪：用 AAER 評分、依舞弊手法設計紅旗、痕跡檢查（2026-12-13，在任何第六輪輸出之前寫定）
使用者同意用 AAER 做三件事（2026-12-13），但 AAER 內容絕不給流程中的任何 agent（避免看到未來）。

- **AAER 內容放哪裡**：每家的「SEC 指控什麼」寫在 `data/audit_v5/<case>/private/target.json`（不進 repo）。只有下面兩個評估步驟讀得到，流程步驟的指令本來就禁止讀其他檔案。內容來自 SEC 新聞稿與 Litigation Release（來源列在 v4 `error_analysis.md`）。
- **注意**：第五輪的紅旗分類輸出已經產生、我也看過，所以第 1 項不是盲測；比對改由另外的 agent 做，且它不知道哪家是舞弊公司。

### 1. 命中真正問題（取代數紅旗）
- 3 個目標：T1 = c004（放款損失準備與提存太低、減損放款沒認、OREO 沒減損，FY2010）；T2 = c042（2012 年新聞稿宣布數百萬美元協議但省略條件、產品量產說法不實）；T3 = c015（FY2009 財務服務附註的減損放款與特定準備低估、回覆 SEC 的說法不實、零件沒單獨列部門、2009 年 Q2–Q3 現金流量表兩個科目高估）。
- 比對 agent（`prompts.py issuehit`）讀一家公司的第五輪紅旗分類（ft_1、ft_2），對 T1–T3 各判 yes / partly / no。10 家公司都跑，每家 1 次（同時判兩次分類）。agent 不知道哪家是舞弊公司，只被告知「多數公司都不符合」。
- 「穩定命中」= ft_1 與 ft_2 都判 yes。
- 判讀：某目標「命中有用」= 該舞弊公司穩定命中，且 7 家對照中至多 1 家穩定命中同一目標。另報同產業對照（T1、T3 看銀行與金融業 c035、c002；T2 看 c009）。

### 2. 痕跡檢查（任務上限）
- 痕跡 agent（`prompts.py footprint`）知道 SEC 指控內容，只能查 T 之前的證據庫，對每個指控要素評 2（文件本身就看得出問題）、1（間接跡象，審計人員會追查）、0（找不到）。c004、c042、c015 各跑 2 次。整體分數 = 各要素最高分；兩次不同時兩個都報，用較低者當保守估計。
- 其餘 6 家 v4 舞弊公司（c023、c059、c016、c029、c058、c056）沒有 v5 證據庫，本輪只做書面分類：指控期間是否在 FY t 報表內、方向（高估或壓低）、金額占比、預期痕跡在哪類文件。標為「暫定」。建這 6 家的證據庫要抓 EDGAR，需要使用者在環境設定裡提供 SEC_UA，之後再做。
- 判讀：痕跡為 0 的公司，任何只讀公開文件的方法都不該期待抓到；有痕跡（2）但流程沒命中的，是流程的問題。

### 3. 依舞弊手法設計紅旗（本輪只寫設計，不跑）
- 手法分類依 COSO 2010（Beasley 等，1998–2007 年 347 件 SEC 舞弊案）：營收認列不當 61%（虛構 48%、提前 35%）、資產高估 51%、費用或負債低估 31%、挪用資產 14%、只有揭露不當 1%；另有關係人 18%、內線交易 24%。
- 每種手法寫出：在公開文件哪裡會留下痕跡、程式能算的指標、交給模型查證的問題、以及在一般公司也常見的「無害解釋」。取代第五輪那種不分手法的通用紅旗。
- 實作與測試要另外寫進設計並經使用者同意。

## 9. 修訂紀錄
- 2026-12-12：初稿
- 2026-12-12（跑的過程中，結果出來前）：化名修正。第一次探針從 ticker、網址、郵遞區號、電話認出兩家銀行，加入 SCRUB 規則、從 10-K 抓 ticker、郵遞區號/街道/州名與縮寫對照，並刪掉有洩漏的第一輪輸出重跑。c015、c042 另加手動品牌/產品/城市對照（`private/extra.json`），名稱比對改成允許無空白（UniPixel）。ledger-add 加檔案鎖（平行寫入）。B+ 與 single 改寫到另一個 run（`v5p_bplus`），避免寫進 v5 的帳本
- 2026-12-13：新增第 10 節（評審 v2），在任何 v2 輸出之前提交（commit 1642ecd）
- 2026-12-13：新增第 11 節（配對比較與記憶測試），在任何第三輪輸出之前提交
- 2026-12-13：新增第 12 節（換一對：c042 對 c009），在任何第四輪輸出之前提交
- 2026-12-13：新增第 13 節（紅旗基準率），在任何第五輪輸出之前提交
- 2026-12-13：新增第 14 節（AAER 評分、痕跡檢查、手法紅旗設計），在任何第六輪輸出之前提交
