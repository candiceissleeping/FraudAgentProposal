# Fraud Agent Proposal — EDGAR-CORPUS 10-K 風險實驗

## 實驗目標
從 [EDGAR-CORPUS](https://huggingface.co/datasets/eloukas/edgar-corpus) 選 10 家公司，閱讀各自的 10-K，
找出公司「有問題」的證據（也可能沒有問題），最後給每家公司一個 **0–100 風險分數**，並附上判分原因（引用 10-K 原文）。

## 實驗設計
| 組別 | 公司（10-K 申報年度） | 用途 |
|---|---|---|
| Treatment（事後證實有問題） | Enron (FY2000), WorldCom (FY2001), HealthSouth (FY2001), Lehman Brothers (FY2007), Valeant (FY2014), Kraft Heinz (FY2017) | 檢驗方法能否在問題公開**之前**的 10-K 找到警訊 |
| Control（無已知會計舞弊） | Microsoft, Costco, Johnson & Johnson, Apple（皆 FY2019） | 檢驗誤報率 |

公司清單在 `config/companies.json`。每家選的是問題爆發**前**最後一份 10-K，避免直接讀到事後揭露。
注意：EDGAR-CORPUS 的 `year` 是**會計年度**（例如 WorldCom 2002 是 2004 年才申報、已含重編的 FY2002 10-K）。
GE 原本在名單中，但其 FY2016 10-K 在資料集中為空（年報以引用方式併入），改用 Kraft Heinz。

**結果：**
- 第一輪：[`results/analyst_review.md`](results/analyst_review.md)（最終分數與理由）、`results/rule_based_report.md`（關鍵字初評）
- 第二輪（遮蔽名稱 + 預先登錄規則，5 組同產業配對）：[`results/blind_review.md`](results/blind_review.md)
  - 流程：`blind_rubric.md` → `python -m experiment.edgar_risk.blind` → `blind_scores.md` → `--unblind`
- 第三輪（候選名單隨機抽樣 + 強化遮蔽 + 揭盲前提交三種分數）：[`results/round3/review.md`](results/round3/review.md)
  - 流程：`config/round3_pool.json` + `results/round3/rubric_v2.md` → `python -m experiment.edgar_risk.round3 draw` → `scores.csv` → `round3 unblind`
- 第四輪（36 組配對、每產業 ≥3 組、遮蔽加上網址 / 電子郵件）：[`results/round4/review.md`](results/round4/review.md)
  - 關鍵字 AUC 0.56、規則 v2 0.66、整體判斷 0.78（受辨識污染，62/72 被認出）
  - 流程：`config/round4_pool.json` + `results/round4/protocol.md` → `round3 draw --round 4` → `scores.csv` → `round3 unblind --round 4` → `round4_sensitivity`
- 第五輪（加入財務數字特徵 Beneish M / Dechow F，與報表一致性檢查 C；同第四輪 72 份）：[`results/round5/review.md`](results/round5/review.md)
  - M 0.61、F 0.57、C 0.53、T+F+C 0.59；三個預先登錄假設都不成立。M 前 10 名中 8 家是問題公司
  - 流程：`results/round5/protocol.md` → SEC 原始申報檔 → `raw_values.tsv`（人工讀值）→ `round5 features` → `check_review.tsv`（人工判定）→ `round5 evaluate`
- 全部 102 份總表：`results/summary_table.csv`

## 流程
1. **抓資料** `python -m experiment.edgar_risk.fetch`
   逐年串流 Hugging Face 上的原始 jsonl（每年約 1.2 GB），只保留目標公司的列，不存整個檔案。
   離線模式：`--local-jsonl <檔案>`。
2. **規則式評分** `python -m experiment.edgar_risk.score`
   在 Item 1A / 3 / 7 / 8 / 9 / 9A 中逐句比對紅旗，排除否定句（如 "no material weakness"）。
   產出 `results/<cik>_<year>.json`（完整證據）與 `results/rule_based_report.md`。
3. **分析師覆核**：人工（或 LLM）閱讀步驟 2 的證據與原文，調整分數並寫下理由，輸出 `results/analyst_review.md`。

## 評分規則（rule-based）
| 類別 | 上限分數 |
|---|---|
| Going-concern 疑慮 | 25 |
| 財報重編 Restatement | 20 |
| 內控重大缺失 Material weakness | 20 |
| 監管 / 刑事調查（SEC、DOJ、subpoena） | 15 |
| 證券集體訴訟 | 10 |
| 更換會計師 / 意見不合 | 10 |
| 表外 / 關係人結構（SPE、VIE、Repo） | 10 |
| 激進會計（bill-and-hold、mark-to-model、費用資本化） | 10 |
| 流動性 / 債務契約壓力 | 10 |
| 大額減損 | 5 |

每類分數 = 上限 × min(命中句數, 3) / 3；總分上限 100。
等級：0–24 Low、25–49 Moderate、50–74 Elevated、75–100 High。

## 限制
- **事後偏誤**：Treatment 公司是因為事後出事才被選中；分析師覆核階段必須只引用 10-K 原文，不可引用事後知識。
- 舞弊常常**不會**寫在 10-K 裡（Enron、WorldCom 的 10-K 表面看起來可能很乾淨），規則式分數低不代表公司安全。
- 2003 年前的 10-K 沒有 Item 9A（SOX 404 之前），內控類訊號天生較少。
- 關鍵字比對無法理解語意；判斷交由第 3 步覆核。

## 測試
`python -m unittest discover -s tests -t .`

---

# EDINET-Bench 舞弊偵測 AI Agent（2026-12 起的論文主線）

基準：EDINET-Bench（Sugiura 等，ICLR 2026，arXiv:2506.08762）的會計舞弊偵測任務。

| 文件 | 內容 |
|---|---|
| [`reports/edinet-agent-research-design.md`](reports/edinet-agent-research-design.md) | 研究設計（預先登錄草案）：研究問題、假設、比較表、外部資訊四條件、檢定、判讀標準、成本 |
| [`reports/edinet-agent-pilot-train.md`](reports/edinet-agent-pilot-train.md) | 訓練集試驗結果：基準重現、三個元件的最小版本 |
| [`reports/edinet-bench-followup-search.md`](reports/edinet-bench-followup-search.md) | 後續研究補查：有沒有人做過 agent 或拿到更高成績 |

程式在 `experiment/edinet/`，結果在 `results/edinet/`。**測試集尚未開啟**；`experiment/edinet/data.py` 會擋下讀取測試集的呼叫。

```
python -m experiment.edinet.data download        # 從 Hugging Face 下載訓練集（不放進 repo）
python -m experiment.edinet.numeric cv           # 傳統模型與捷徑參考線（訓練集、分公司交叉驗證）
python -m experiment.edinet.sections probe       # 各文字段落的訊號
python -m experiment.edinet.pilot subset         # 抽出 100 份試驗子集（固定種子）
python -m experiment.edinet.pilot run b0 --rep 1 # 單次提問基準；其他條件：b0_tables、e1、e2、n1
python -m experiment.edinet.external run web_open; python -m experiment.edinet.external judge; python -m experiment.edinet.external audit
python -m experiment.edinet.analyze              # 彙整表格
python -m experiment.edinet.power                # 檢定力模擬
python -m unittest tests.test_edinet
```

LLM 呼叫透過 `claude -p`（這個環境沒有 API 金鑰）。離線條件每次呼叫都檢查七項（沒有工具、沒有上網等），做法沿用分支 `claude/peaceful-hawking-w6z0fz` 的 `experiment/mem_isolated.py`。

## 任務選擇與 DocFinQA 小試驗（2026-12-03）

- 報告：`reports/agent-task-options-and-docfinqa-pilot.md`（路線 B、C 的查證，與 DocFinQA 開發集 100 題的四種做法比較）
- 重跑：`python -m experiment.docfinqa.pilot download | subset | run <closed|full|rag|agent> | report`
- FinLongDocQA（2026-12-05，同一份報告第 5 節）：`python -m experiment.finlongdocqa.pilot subset | run <arm> | report`；資料需先放到 `data/finlongdocqa/`；設計版 agent：`python -m experiment.finlongdocqa.agent2 run`

## 跨多份年報的題目：小試驗（2026-12-05）

- 報告：`reports/crossdoc-pilot.md`（每題 8 到 12 份年報，單次提問放不下；標準答案由證管會結構化數字自動產生）
- 重跑：`python -m experiment.crossdoc.sec link`、`python -m experiment.crossdoc.sec facts 200`、`python -m experiment.crossdoc.build`、`python -m experiment.crossdoc.pilot run <closed|rag|agent|full_trunc>`、`python -m experiment.crossdoc.pilot report`

## 研究方向討論整理

- `reports/research-direction-summary.md`：五個方向各做了什麼、結果、可行與否的理由（2026-12-05）

## 美國資料的舞弊偵測可行性

- `reports/us-fraud-multiyear-feasibility.md`：多年年報加離線公開資料偵測舞弊，資料拿不拿得到、樣本夠不夠、別人做過什麼（2026-12-07，沒有跑模型）
- 重現計數：`python -m experiment.restatement.sec_events universe`、`fetch`、`count`

## 美國舞弊偵測小試驗

- `reports/us-fraud-pilot.md`：30 家舞弊公司加 30 家配對的正常公司，單次提問對 agent（2026-12-07）
- 重現：`python -m experiment.fraudus.build select`、`texts`；`python -m experiment.fraudus.pilot run <single_1y|single_5y|agent_5y|agent_ext>`；`python -m experiment.fraudus.pilot report`
- 換 session 接手用的說明：`reports/next-session-prompt-us-fraud.md`
- `reports/us-fraud-pilot-full-reports.md`：同樣 60 家改用含財務報表的原始年報重跑單次提問與最簡 agent（2026-12-08）。Agent 0.744、單次提問 0.702，看不出差別；和沒有報表時幾乎相同。追加「只給公司名、不給年報」：0.708，和讀年報的兩種做法也看不出差別
- 重現：`python -m experiment.fraudus.edgar texts`、`check`（需要環境變數 `SEC_CONTACT`）；`python -m experiment.fraudus.pilot run <single_5y|agent_5y|name_only> --source full`；`python -m experiment.fraudus.pilot report --source full`
- `reports/auditor-fraud-procedures.md`：審計準則（PCAOB AS 2401、AS 2110、AS 2810）裡審計人員怎麼查舞弊，哪些步驟只看年報做得到；設計 agent 用（2026-12-08，沒有跑模型）
- `reports/agent-audit-design-draft.md`：照審計準則順序設計的 agent 流程與提示草稿（2026-12-08，草案，還沒寫進程式、沒有跑模型）
- 分步版 agent（做法 B）：`python -m experiment.fraudus.audit_agent subset | run | report`（10 組配對試跑）
- `reports/prompts-all-arms.md`：每個實驗組（single_1y、single_5y、agent_5y、agent_ext、agent_v2、name_only、分步審計 agent 各步驟）的完整提示，由 `python -m experiment.fraudus.prompts_doc` 從程式常數產生
