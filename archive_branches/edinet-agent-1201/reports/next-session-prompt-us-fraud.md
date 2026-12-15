# 新 session 用的 prompt：美國舞弊偵測小試驗，用含財務報表的原始年報重跑

以下整段貼進新 session 即可。開新 session 前，請先確認雲端環境 **FraudAgentProposal** 的設定裡有環境變數 `SEC_CONTACT`（值是要告知美國證管會的聯絡信箱），並用這個環境開 session。

---

你接手一個碩士論文的小試驗。使用者是研究生，用繁體中文溝通；沒有機器學習背景的指導老師也會看產出。請先讀下面列的檔案，再照「要做的事」做完後回報。

# 先讀

- `reports/research-direction-summary.md`：之前試過哪些方向、為什麼不行。
- `reports/us-fraud-multiyear-feasibility.md`：現在這個題目的資料與樣本數。
- `reports/us-fraud-pilot.md`：小試驗的做法、結果，以及第 9 節的資料問題。
- `experiment/fraudus/pilot.py` 開頭的說明：四種做法、事先寫好的判讀標準、設計版 agent。
- `experiment/fraudus/edgar.py`：下載與解析原始年報的程式。

以上都在分支 `claude/edinet-agent-1201`。如果這個 session 指定了別的分支，從 `claude/edinet-agent-1201` 的內容開始做。

# 現在的題目（已定案，不要重新討論）

用 AI agent 讀一家美國上市公司 5 年的年報，判斷目標年度的財報有沒有舞弊；要比同一個模型的單次提問更準。

| 已定的條件 | 內容 |
|---|---|
| 標準答案 | 美國證管會會計舞弊處分名單（AAER），取自 Bao 等人 2020 年論文釋出的公開檔案 |
| 上網 | 實驗中的 agent 不上網 |
| 離線外部資料 | 可以用，只要日期早於舞弊被揭露 |
| 模型的記憶 | 不區分記憶還是推理，不需要另外的對照 |
| 成功的定義 | Agent 贏過同一個模型的單次提問 |
| 模型 | Claude Sonnet 5.5，透過 `claude -p` 呼叫（做法見 `experiment/edinet/llm.py`） |

# 已經知道的結果

60 家公司（30 家舞弊、30 家配對的正常公司），資料來自免費語料 EDGAR-CORPUS：

| 做法 | AUC |
|---|---|
| 單次提問，1 年 | 0.660 |
| 單次提問，5 年 | 0.706 |
| 最簡 agent，5 年 | 0.745 |
| Agent 加同業年報 | 0.706 |
| 設計版 agent，5 年 | 0.713 |

依事先的標準，所有比較都是「看不出差別」。之後發現這份語料**沒有財務報表的表格**（300 份年報只有 54 份找得到總資產的數字），所以這些結果是在「只有文字」的年報上得到的，「數值計算」沒有真的被測試到。

# 要做的事

1. 確認環境變數存在，不要把它的值印出來或寫進任何檔案：`echo "${SEC_CONTACT:+set}"`。如果是空的，停下來請使用者到環境設定裡加上，不要自己把信箱寫進指令或程式。
2. 下載 60 家公司各 5 年的原始年報並轉成文字（公司對照表在 `results/fraudus/pilot/key.csv`，不需要重建語料索引）：
   `python -m experiment.fraudus.edgar texts`，接著 `python -m experiment.fraudus.edgar check`。
3. 回報給使用者：幾份年報現在找得到財務報表；5 份合計多長；幾家公司放不進一次提問（上限約 220 萬字元）；重跑的預估花費。**等使用者同意預算後才跑模型。**
4. 同意後，用同樣的 60 家、同樣的做法與判讀標準重跑：
   `python -m experiment.fraudus.pilot run <single_1y|single_5y|agent_5y|agent_v2> --source full`，然後 `python -m experiment.fraudus.pilot report --source full`。
   單次提問放不下時的處理規則已經寫在 `pilot.py` 的 `use_full_reports` 裡，不要更改。
5. 把結果寫成 `reports/us-fraud-pilot-full-reports.md`（表格為主，術語第一次出現時用一句話解釋），更新 README，commit 並 push。

# 規則

- 回報要誠實：失敗和沒有差別的結果照實寫，不要誇大。自己的推論要標明是推論。
- 數字不要憑記憶寫；引用文獻要標明是讀了全文、摘要還是片段。
- 判讀標準和設計在跑模型之前 commit，跑完不改。
- 保留的 84 家舞弊公司（`build.py` 的 `eligible_fraud`）不要動。EDINET-Bench 的測試集不要跑。
- 不要把聯絡信箱、API 金鑰、會議錄音或文字稿放進 repo；也不要把信箱放進送給證管會以外任何服務的請求。
- AAER 名單檔案沒有標示授權條款，不要把整份名單放進 repo。
- 只 commit 並 push 到這個 session 指定的分支；不要改其他分支，不要開 pull request。
- 需要使用者決定的事：預算、更改環境的連線設定。

# 這個環境抓得到與抓不到的資料

| 來源 | 狀態 |
|---|---|
| `data.sec.gov`（申報清單、結構化數字） | 可以，不需要聯絡信箱 |
| `www.sec.gov/Archives`（原始年報） | 需要 `SEC_CONTACT`；下載速度請維持在每秒 10 次以下 |
| Hugging Face 上的 EDGAR-CORPUS | 可以，但沒有表格 |
| AAER 名單 | GitHub `JarFraud/FraudDetection` 的 `AAER_firm_year.csv`；這次重跑用不到 |
