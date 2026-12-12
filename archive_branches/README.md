# 其他分支的文件彙整

2026-12-12 從其他 11 個分支（其餘分支沒有主線缺少的文件）複製到 laughing-fermat 的 Markdown 文件，共 153 份。只複製文件；對應的程式與資料仍在原分支。

規則：
- 路徑是 `archive_branches/<分支>/<原路徑>`，保留原分支的位置，避免和主線同名檔案衝突（例如主線的 `results/round8/` 和 dreamy-volta 的 `results/round8/` 是不同實驗）。
- 同一份文件在多個分支都有時，只取最新分支的版本。
- 沒有複製：各分支的 `README.md` 和 `results/methods_overview.md`（主線已有較新版本）、程式、原始資料與模型輸出。
- 這裡的內容是舊紀錄，引用的數字與文獻請回原文件與原分支核對。

## 和目前主題（舞弊＋跨文件稽核 agent）最相關

- [提案：不受記憶污染的 LLM 財報舞弊風險偵測（11-03）](dreamy-volta-i6oimk/PROPOSAL.md)
- [研究方向整理：只有跨多份年報的題目 agent 明顯領先（12-01～12-05）](edinet-agent-1201/reports/research-direction-summary.md)
- [跨多份年報先導](edinet-agent-1201/reports/crossdoc-pilot.md)
- [稽核 agent 設計草稿](edinet-agent-1201/reports/agent-audit-design-draft.md)
- [審計師的舞弊查核程序](edinet-agent-1201/reports/auditor-fraud-procedures.md)
- [美國舞弊先導](edinet-agent-1201/reports/us-fraud-pilot.md)
- [跨國執法資料](cross-country-cases-1201/reports/cross-country-enforcement-data.md)
- [記憶實驗結論](peaceful-hawking-w6z0fz/results/mem_conclusion.md)
- LLM 記憶污染文獻筆記：[`research_notes/`](edinet-agent-1201/research_notes/)、[報告](edinet-agent-1201/reports/)

## 全部文件（依分支）

### peaceful-hawking-w6z0fz

2026-11-17，記憶實驗（樣本內 4.02／AAER、隔離環境、模型比較）、晚申報基準；含 dreamy-volta 的較新版文件

| 文件 | 標題 |
|---|---|
| [data/mem_aaer/prompt_L1.md](peaceful-hawking-w6z0fz/data/mem_aaer/prompt_L1.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_aaer/prompt_L2.md](peaceful-hawking-w6z0fz/data/mem_aaer/prompt_L2.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_aaer/prompt_L3.md](peaceful-hawking-w6z0fz/data/mem_aaer/prompt_L3.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_insample/prompt.md](peaceful-hawking-w6z0fz/data/mem_insample/prompt.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_insample/small/prompt_A1.md](peaceful-hawking-w6z0fz/data/mem_insample/small/prompt_A1.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_insample/small/prompt_A2.md](peaceful-hawking-w6z0fz/data/mem_insample/small/prompt_A2.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_insample/small/prompt_B1.md](peaceful-hawking-w6z0fz/data/mem_insample/small/prompt_B1.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_insample/small/prompt_B2.md](peaceful-hawking-w6z0fz/data/mem_insample/small/prompt_B2.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_isolated/prompt.md](peaceful-hawking-w6z0fz/data/mem_isolated/prompt.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [data/mem_isolated_oot/prompt.md](peaceful-hawking-w6z0fz/data/mem_isolated_oot/prompt.md) | Memory-only baseline (isolated rerun of round 8 MEM) |
| [results/lit_review/README.md](peaceful-hawking-w6z0fz/results/lit_review/README.md) | 文獻探討：整合性回顧（ARS deep-research `lit-review`，2026-11-09） |
| [results/lit_review/phase2_bibliography/T1_bibliography.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/T1_bibliography.md) | 主題 1 書目（Phase 2，bibliography_agent）：LLM 財報舞弊分數的三分解——記得結果、公司類型、讀到的內容 |
| [results/lit_review/phase2_bibliography/T2_bibliography.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/T2_bibliography.md) | 主題 2 書目（Phase 2）：可驗證的「無外部資訊」評估環境——LLM 與 agent 評估中的工具與網路洩漏 |
| [results/lit_review/phase2_bibliography/T3_bibliography.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/T3_bibliography.md) | 主題 3 文獻書目：匿名化與再識別的取捨（Phase 2，bibliography_agent） |
| [results/lit_review/phase2_bibliography/T4_bibliography.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/T4_bibliography.md) | 主題 4 書目：LLM 自述知識的可靠度——模型說「我知道」時，真的知道嗎？ |
| [results/lit_review/phase2_bibliography/T5_bibliography.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/T5_bibliography.md) | 主題 5 書目（Phase 2）：結果不可能被記得時，LLM 能從年報讀出多少舞弊訊號？——時間外 benchmark |
| [results/lit_review/phase2_bibliography/dreamy_round10_lit_review.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_bibliography/dreamy_round10_lit_review.md) | 文獻探討：LLM 財報舞弊偵測可比較的 benchmark 與記憶問題 |
| [results/lit_review/phase2_verification/verification.md](peaceful-hawking-w6z0fz/results/lit_review/phase2_verification/verification.md) | 來源查核結果（Phase 2，source verification） |
| [results/lit_review/phase3_synthesis/T1_synthesis.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/T1_synthesis.md) | 主題 1 綜整（Phase 3，synthesis_agent）：LLM 財報舞弊分數的三分解——記得結果、公司類型、讀到的內容 |
| [results/lit_review/phase3_synthesis/T2_synthesis.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/T2_synthesis.md) | 主題 2 綜整（Phase 3，synthesis_agent）：可驗證的「無外部資訊」評估環境——LLM 與 agent 評估中的工具與網路洩漏 |
| [results/lit_review/phase3_synthesis/T3_synthesis.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/T3_synthesis.md) | 主題 3 綜整（Phase 3，synthesis_agent）：匿名化與再識別的取捨——財務資訊要粗到什麼程度，LLM 才認不出公司、又不失判斷力？ |
| [results/lit_review/phase3_synthesis/T4_synthesis.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/T4_synthesis.md) | 主題 4 綜整（Phase 3，synthesis_agent）：LLM 自述知識的可靠度——模型說「我知道」時，真的知道嗎？ |
| [results/lit_review/phase3_synthesis/T5_synthesis.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/T5_synthesis.md) | 主題 5 綜整（Phase 3，synthesis_agent）：結果不可能被記得時，LLM 能從年報讀出多少舞弊訊號？——時間外 benchmark |
| [results/lit_review/phase3_synthesis/integration.md](peaceful-hawking-w6z0fz/results/lit_review/phase3_synthesis/integration.md) | 跨主題整合（Phase 3 總綜整） |
| [results/lit_review/phase4_gap_audit/audit.md](peaceful-hawking-w6z0fz/results/lit_review/phase4_gap_audit/audit.md) | 缺口與宣稱查核（Phase 4，2026-11-10） |
| [results/lit_review/protocol.md](peaceful-hawking-w6z0fz/results/lit_review/protocol.md) | 文獻探討檢索規範（整合性回顧，ARS deep-research `lit-review` 模式） |
| [results/lit_review/references.md](peaceful-hawking-w6z0fz/results/lit_review/references.md) | 文獻總表（整合性回顧，5 個主題合併去重） |
| [results/mem_aaer/evaluation.md](peaceful-hawking-w6z0fz/results/mem_aaer/evaluation.md) | 時間內 AAER 樣本隔離 MEM：結果 |
| [results/mem_aaer/protocol.md](peaceful-hawking-w6z0fz/results/mem_aaer/protocol.md) | 時間內 AAER 樣本的隔離 MEM：擴大樣本（預先登錄，2026-11-16） |
| [results/mem_conclusion.md](peaceful-hawking-w6z0fz/results/mem_conclusion.md) | 第八輪 MEM（只給公司名稱）高 AUC 的來源：結論（2026-11-09） |
| [results/mem_experiments_report.md](peaceful-hawking-w6z0fz/results/mem_experiments_report.md) | 第八輪 MEM 驗證實驗：完整報告（實驗 A–E，2026-11-06 至 11-09） |
| [results/mem_factcheck/evaluation.md](peaceful-hawking-w6z0fz/results/mem_factcheck/evaluation.md) | 實驗 3：模型「知道出事」自述的查核結果 |
| [results/mem_factcheck/protocol.md](peaceful-hawking-w6z0fz/results/mem_factcheck/protocol.md) | 實驗 3：模型「知道出事」的自述是真實記憶嗎（預先登錄，2026-11-08） |
| [results/mem_followup_experiments.md](peaceful-hawking-w6z0fz/results/mem_followup_experiments.md) | 測記憶之後做的實驗：整理（2026-11-07 至 11-09） |
| [results/mem_insample/evaluation.md](peaceful-hawking-w6z0fz/results/mem_insample/evaluation.md) | 時間內 4.02 樣本隔離 MEM：結果 |
| [results/mem_insample/protocol.md](peaceful-hawking-w6z0fz/results/mem_insample/protocol.md) | 時間內 4.02 樣本的隔離 MEM（預先登錄，2026-11-16） |
| [results/mem_insample/small/evaluation.md](peaceful-hawking-w6z0fz/results/mem_insample/small/evaluation.md) | 加做：較短名單（每份約 14 對，同第八輪） |
| [results/mem_isolated/design.md](peaceful-hawking-w6z0fz/results/mem_isolated/design.md) | 第八輪 MEM 純記憶實驗：無法上網的實驗環境設計（2026-11-06） |
| [results/mem_isolated/evaluation.md](peaceful-hawking-w6z0fz/results/mem_isolated/evaluation.md) | 第八輪 MEM 隔離重跑：結果 |
| [results/mem_isolated/manual/README.md](peaceful-hawking-w6z0fz/results/mem_isolated/manual/README.md) | 本機重跑（使用者的 Mac，2026-11-07） |
| [results/mem_isolated/run_it_yourself.md](peaceful-hawking-w6z0fz/results/mem_isolated/run_it_yourself.md) | 自己在 terminal 跑一次（先確認不能上網，再跑 run1） |
| [results/mem_isolated_oot/evaluation.md](peaceful-hawking-w6z0fz/results/mem_isolated_oot/evaluation.md) | 時間外樣本（第九輪 27 對）隔離 MEM：結果 |
| [results/mem_isolated_oot/protocol.md](peaceful-hawking-w6z0fz/results/mem_isolated_oot/protocol.md) | 時間外樣本的隔離 MEM（預先登錄，2026-11-07） |
| [results/mem_models/evaluation.md](peaceful-hawking-w6z0fz/results/mem_models/evaluation.md) | 不同模型的隔離 MEM：結果 |
| [results/mem_models/protocol.md](peaceful-hawking-w6z0fz/results/mem_models/protocol.md) | 不同模型的隔離 MEM（預先登錄，2026-11-07） |
| [results/mem_type/README.md](peaceful-hawking-w6z0fz/results/mem_type/README.md) | 實驗 E 完整說明：除了「記不記得出事」，模型有沒有用到公司類型？ |
| [results/mem_type/evaluation.md](peaceful-hawking-w6z0fz/results/mem_type/evaluation.md) | 實驗 E2：公司類型卡評分結果（等級 L3） |
| [results/mem_type/protocol.md](peaceful-hawking-w6z0fz/results/mem_type/protocol.md) | 實驗 E：除了「記不記得出事」，模型有沒有用到公司類型？（預先登錄，2026-11-09） |
| [results/nt_baseline.md](peaceful-hawking-w6z0fz/results/nt_baseline.md) | 延遲申報次數基準：三個樣本（事後分析） |
| [results/research_topics.md](peaceful-hawking-w6z0fz/results/research_topics.md) | 研究主題發想（依 peaceful-hawking 與 dreamy-volta 兩個分支的實驗，2026-11-09） |

### dreamy-volta-i6oimk

2026-11-03，第 8–10 輪（事實卡架構、記憶基準 MEM、時間外驗證）、PROPOSAL.md、文獻回顧 v1–v3

| 文件 | 標題 |
|---|---|
| [PROPOSAL.md](dreamy-volta-i6oimk/PROPOSAL.md) | 提案：不受記憶污染的 LLM 財報舞弊風險偵測 |
| [data/round10/prompt_A.md](dreamy-volta-i6oimk/data/round10/prompt_A.md) | Round 10 group A — zero-shot fraud assessment (replication baseline; prompt written by us, not the original authors') |
| [data/round10/prompt_B.md](dreamy-volta-i6oimk/data/round10/prompt_B.md) | Round 10 group B — zero-shot fraud assessment on a masked report |
| [data/round10/prompt_C.md](dreamy-volta-i6oimk/data/round10/prompt_C.md) | Round 10 group C — name-only memory probe |
| [data/round8/extract_prompt.md](dreamy-volta-i6oimk/data/round8/extract_prompt.md) | Round 8 fact extraction task |
| [data/round8/judge_prompt.md](dreamy-volta-i6oimk/data/round8/judge_prompt.md) | Round 8 judge task |
| [data/round8/memory_prompt.md](dreamy-volta-i6oimk/data/round8/memory_prompt.md) | Round 8 memory-only baseline |
| [data/round8/probe_closed_prompt.md](dreamy-volta-i6oimk/data/round8/probe_closed_prompt.md) | Round 8 re-identification probe (closed set) |
| [data/round8/probe_open_prompt.md](dreamy-volta-i6oimk/data/round8/probe_open_prompt.md) | Round 8 re-identification probe (open set) |
| [data/round9b/memory_prompt.md](dreamy-volta-i6oimk/data/round9b/memory_prompt.md) | Round 9b memory-only baseline (AAER probe) |
| [data/round9b/probe_closed_prompt.md](dreamy-volta-i6oimk/data/round9b/probe_closed_prompt.md) | Round 9 re-identification probe (closed set) |
| [data/round9b/probe_open_prompt.md](dreamy-volta-i6oimk/data/round9b/probe_open_prompt.md) | Round 9b re-identification probe (open set) |
| [data/round9f/screen_prompt.md](dreamy-volta-i6oimk/data/round9f/screen_prompt.md) | Round 9f AAER screening task |
| [data/round9g/raw_prompt.md](dreamy-volta-i6oimk/data/round9g/raw_prompt.md) | Round 9g task: risk score from a full 10-K |
| [results/round10/lit_review.md](dreamy-volta-i6oimk/results/round10/lit_review.md) | 文獻探討：LLM 財報舞弊偵測可比較的 benchmark 與記憶問題 |
| [results/round10/protocol.md](dreamy-volta-i6oimk/results/round10/protocol.md) | 第十輪：復刻 FraudDebate-Agent 的 LLM 基準，量測記憶的影響（預先登錄） |
| [results/round8/evaluation.md](dreamy-volta-i6oimk/results/round8/evaluation.md) | 第八輪評估輸出（程式產生） |
| [results/round8/mem_rerun/README.md](dreamy-volta-i6oimk/results/round8/mem_rerun/README.md) | 第八輪 MEM 重新執行（2026-11-03） |
| [results/round8/protocol.md](dreamy-volta-i6oimk/results/round8/protocol.md) | 第八輪：去除記憶污染的 LLM 舞弊風險評分（預先登錄） |
| [results/round8/review.md](dreamy-volta-i6oimk/results/round8/review.md) | 第八輪結果：去除記憶污染的 LLM 舞弊風險評分 |
| [results/round9/evaluation.md](dreamy-volta-i6oimk/results/round9/evaluation.md) | 第九輪評估輸出（程式產生） |
| [results/round9/protocol.md](dreamy-volta-i6oimk/results/round9/protocol.md) | 第九輪：時間外驗證（預先登錄） |
| [results/round9/review.md](dreamy-volta-i6oimk/results/round9/review.md) | 第九輪結果：時間外驗證（模型不可能知道結果的樣本） |
| [results/round9b/evaluation.md](dreamy-volta-i6oimk/results/round9b/evaluation.md) | 第九輪 b 評估輸出（程式產生） |
| [results/round9b/protocol.md](dreamy-volta-i6oimk/results/round9b/protocol.md) | 第九輪 b：AAER 時間外驗證 + 封閉式辨識（預先登錄） |
| [results/round9b/review.md](dreamy-volta-i6oimk/results/round9b/review.md) | 第九輪 b 結果：AAER 時間外案例 + 封閉式辨識 |
| [results/round9c/evaluation.md](dreamy-volta-i6oimk/results/round9c/evaluation.md) | 第九輪 c 評估輸出（程式產生） |
| [results/round9c/protocol.md](dreamy-volta-i6oimk/results/round9c/protocol.md) | 第九輪 c：匿名化階梯——讓「給名單」也認不出公司（預先登錄） |
| [results/round9c/review.md](dreamy-volta-i6oimk/results/round9c/review.md) | 第九輪 c 結果：給名單也認不出公司的評分輸入 |
| [results/round9d/evaluation.md](dreamy-volta-i6oimk/results/round9d/evaluation.md) | 第九輪 d 評估輸出（程式產生） |
| [results/round9d/protocol.md](dreamy-volta-i6oimk/results/round9d/protocol.md) | 第九輪 d：AAER 樣本上的類別計數卡（預先登錄） |
| [results/round9d/review.md](dreamy-volta-i6oimk/results/round9d/review.md) | 第九輪 d 結果：模型「記得」AAER 的樣本上，能不能把記憶擋住 |
| [results/round9e/evaluation.md](dreamy-volta-i6oimk/results/round9e/evaluation.md) | 第九輪 e 評估輸出（程式產生） |
| [results/round9e/protocol.md](dreamy-volta-i6oimk/results/round9e/protocol.md) | 第九輪 e：L3 卡作為最終評分輸入（預先登錄） |
| [results/round9e/review.md](dreamy-volta-i6oimk/results/round9e/review.md) | 第九輪 e 結果與最終判定：L3 紅旗總數卡 |
| [results/round9f/evaluation.md](dreamy-volta-i6oimk/results/round9f/evaluation.md) | 第九輪 f 評估輸出（程式產生） |
| [results/round9f/protocol.md](dreamy-volta-i6oimk/results/round9f/protocol.md) | 第九輪 f：擴大 AAER 樣本（預先登錄） |
| [results/round9f/review.md](dreamy-volta-i6oimk/results/round9f/review.md) | 第九輪 f 結果與最終判定：擴大 AAER 樣本（43 對） |
| [results/round9g/evaluation.md](dreamy-volta-i6oimk/results/round9g/evaluation.md) | 第九輪 g 評估輸出（程式產生） |
| [results/round9g/protocol.md](dreamy-volta-i6oimk/results/round9g/protocol.md) | 第九輪 g：時間外樣本上「整份 10-K 直接評分」（預先登錄） |
| [results/round9g/review.md](dreamy-volta-i6oimk/results/round9g/review.md) | 第九輪 g 結果：時間外樣本上「整份 10-K 直接評分」 |

### edinet-agent-1201

2026-12-08，EDINET-Bench、DocFinQA、跨多份年報先導、美國舞弊先導、audit agent v3、方向整理、記憶文獻筆記

| 文件 | 標題 |
|---|---|
| [reports/agent-audit-design-draft.md](edinet-agent-1201/reports/agent-audit-design-draft.md) | 照審計準則順序設計的 agent：流程草案 |
| [reports/agent-task-options-and-docfinqa-pilot.md](edinet-agent-1201/reports/agent-task-options-and-docfinqa-pilot.md) | 論文任務怎麼選：路線 B、路線 C 的查證，與 DocFinQA、FinLongDocQA 小試驗 |
| [reports/auditor-fraud-procedures.md](edinet-agent-1201/reports/auditor-fraud-procedures.md) | 審計人員怎麼查舞弊：美國上市公司審計準則整理（設計 agent 用） |
| [reports/crossdoc-pilot.md](edinet-agent-1201/reports/crossdoc-pilot.md) | 跨多份年報的題目：小試驗（2026-12-05） |
| [reports/edinet-agent-pilot-train.md](edinet-agent-1201/reports/edinet-agent-pilot-train.md) | EDINET-Bench 舞弊偵測 agent：訓練集試驗結果（2026-12-02） |
| [reports/edinet-agent-research-design.md](edinet-agent-1201/reports/edinet-agent-research-design.md) | 在 EDINET-Bench 上做舞弊偵測 AI Agent：研究設計（預先登錄草案 v1） |
| [reports/edinet-bench-followup-search.md](edinet-agent-1201/reports/edinet-bench-followup-search.md) | EDINET-Bench 後續研究補查（2026-12-01） |
| [reports/literature-followup-1124.md](edinet-agent-1201/reports/literature-followup-1124.md) | 11/24 會議後的文獻補充：記憶與推理、八篇文獻的用途、時間截斷模型、近期資料、報導量、中國與台灣 |
| [reports/llm-memory-bias-bypass-methods.md](edinet-agent-1201/reports/llm-memory-bias-bypass-methods.md) | LLM 的記憶與刻板印象：如何證明、如何繞過 |
| [reports/llm-memory-contamination-unlearning-review.md](edinet-agent-1201/reports/llm-memory-contamination-unlearning-review.md) | LLM 早已記得安隆：記憶可證明，洗白難保證 |
| [reports/memory-literature-talk-outline.md](edinet-agent-1201/reports/memory-literature-talk-outline.md) | 講稿大綱：LLM 的記憶與刻板印象（5 分鐘） |
| [reports/next-session-prompt-edinet-agent.md](edinet-agent-1201/reports/next-session-prompt-edinet-agent.md) | 新 session 用的 prompt：在 EDINET-Bench 上做舞弊偵測 AI Agent |
| [reports/next-session-prompt-us-fraud.md](edinet-agent-1201/reports/next-session-prompt-us-fraud.md) | 新 session 用的 prompt：美國舞弊偵測小試驗，用含財務報表的原始年報重跑 |
| [reports/prompts-all-arms.md](edinet-agent-1201/reports/prompts-all-arms.md) | Prompts of every arm (U.S. fraud pilot) |
| [reports/research-direction-summary.md](edinet-agent-1201/reports/research-direction-summary.md) | 研究方向討論整理（2026-12-01 至 12-05） |
| [reports/us-fraud-multiyear-feasibility.md](edinet-agent-1201/reports/us-fraud-multiyear-feasibility.md) | 可行性查證：用多年年報加離線公開資料偵測舞弊（美國資料） |
| [reports/us-fraud-pilot-full-reports.md](edinet-agent-1201/reports/us-fraud-pilot-full-reports.md) | 小試驗重跑：改用含財務報表的原始年報 |
| [reports/us-fraud-pilot.md](edinet-agent-1201/reports/us-fraud-pilot.md) | 小試驗：用多年年報偵測美國公司的財報舞弊，agent 對單次提問 |
| [research_notes/LLM 記憶污染與遺忘文獻回顧/data_contamination.md](edinet-agent-1201/research_notes/LLM%20記憶污染與遺忘文獻回顧/data_contamination.md) | Data Contamination (Benchmark / Test-Set Leakage) in LLM Evaluation: Definitions, Detection, Mitigation (as of 2026-11-17) |
| [research_notes/LLM 記憶污染與遺忘文獻回顧/entity_bias_debiasing.md](edinet-agent-1201/research_notes/LLM%20記憶污染與遺忘文獻回顧/entity_bias_debiasing.md) | Entity bias, parametric-prior ("stereotype") bias and knowledge conflicts in LLMs, and inference-time methods to make the model judge from the given evidence (literature map, as of 2026-11-17) |
| [research_notes/LLM 記憶污染與遺忘文獻回顧/lookahead_bias_finance.md](edinet-agent-1201/research_notes/LLM%20記憶污染與遺忘文獻回顧/lookahead_bias_finance.md) | Look-ahead bias (temporal leakage / foreknowledge) when using LLMs in finance, economics, accounting and forecasting research: definition, evidence, and remedies (as of November 2026) |
| [research_notes/LLM 記憶污染與遺忘文獻回顧/machine_unlearning.md](edinet-agent-1201/research_notes/LLM%20記憶污染與遺忘文獻回顧/machine_unlearning.md) | Machine Unlearning for Large Language Models: Definitions, Methods, Benchmarks, and Evidence on Whether Unlearning Really Removes Knowledge (as of November 2026) |
| [research_notes/LLM 記憶污染與遺忘文獻回顧/memorization_definitions_detection.md](edinet-agent-1201/research_notes/LLM%20記憶污染與遺忘文獻回顧/memorization_definitions_detection.md) | Memorization in Large Language Models: Formal Definitions and Methods to Prove/Detect It (literature map as of 2026-11-17) |

### intelligent-bohr-2h4kc4

2026-10-17，實驗 1：年度差異（YoY diff）先導

| 文件 | 標題 |
|---|---|
| [docs/exp1_yoy_diff_design.md](intelligent-bohr-2h4kc4/docs/exp1_yoy_diff_design.md) | 實驗一設計：跨年度 10-K 差異能否提升 LLM 舞弊偵測準確度 |
| [results/exp1_attrition.md](intelligent-bohr-2h4kc4/results/exp1_attrition.md) | 實驗一樣本流失表（自動產生，勿手改） |
| [results/exp1_pilot_sub/plan.md](intelligent-bohr-2h4kc4/results/exp1_pilot_sub/plan.md) | 實驗一 30 組試點（子代理版，精簡）— 執行前登錄 |
| [results/exp1_pilot_sub/report.md](intelligent-bohr-2h4kc4/results/exp1_pilot_sub/report.md) | 實驗一 pilot_sub：結果（自動產生） |
| [results/exp1_pilot_sub/summary.md](intelligent-bohr-2h4kc4/results/exp1_pilot_sub/summary.md) | 實驗一 30 組試點（子代理版）— 結果摘要 |
| [results/exp1_smoke/notes.md](intelligent-bohr-2h4kc4/results/exp1_smoke/notes.md) | 實驗一 子代理試跑：揭盲後解讀 |
| [results/exp1_smoke/notes_v2.md](intelligent-bohr-2h4kc4/results/exp1_smoke/notes_v2.md) | 實驗一 子代理試跑 v2：遮蔽 v2 與記憶基準 — 揭盲後解讀 |
| [results/exp1_smoke/plan.md](intelligent-bohr-2h4kc4/results/exp1_smoke/plan.md) | 實驗一 子代理試跑（smoke test）— 執行前登錄 |
| [results/exp1_smoke/plan_v2.md](intelligent-bohr-2h4kc4/results/exp1_smoke/plan_v2.md) | 實驗一 子代理試跑 v2：遮蔽改進 + 記憶基準 — 執行前登錄 |
| [results/exp1_smoke/report.md](intelligent-bohr-2h4kc4/results/exp1_smoke/report.md) | 實驗一 smoke：結果（自動產生） |
| [results/exp1_smoke/report_with_k0.md](intelligent-bohr-2h4kc4/results/exp1_smoke/report_with_k0.md) | 實驗一 smoke_k0：結果（自動產生） |

### compassionate-cerf-mtrype

2026-11-03，第 9–10 輪小公司配對、遮蔽 v2

| 文件 | 標題 |
|---|---|
| [results/round10/results.md](compassionate-cerf-mtrype/results/round10/results.md) | 第十輪結果：再加 10 組小公司（與第九輪合併 13 對） |
| [results/round8/audit_L2.md](compassionate-cerf-mtrype/results/round8/audit_L2.md) | 第八輪 L2 遮蔽檢查（程式輸出） |
| [results/round8/audit_L2_pilot.md](compassionate-cerf-mtrype/results/round8/audit_L2_pilot.md) | 第八輪 L2 遮蔽檢查（程式輸出） |
| [results/round8/audit_L3.md](compassionate-cerf-mtrype/results/round8/audit_L3.md) | 第八輪 L3 遮蔽檢查（程式輸出） |
| [results/round8/audit_L3b.md](compassionate-cerf-mtrype/results/round8/audit_L3b.md) | 第八輪 L3b 遮蔽檢查（程式輸出） |
| [results/round8/audit_L3c.md](compassionate-cerf-mtrype/results/round8/audit_L3c.md) | 第八輪 L3c 遮蔽檢查（程式輸出） |
| [results/round8/pilot_L2_results.md](compassionate-cerf-mtrype/results/round8/pilot_L2_results.md) | 第八輪 L2 試跑結果（第 1–5 組，10 份） |
| [results/round8/pilot_L3_results.md](compassionate-cerf-mtrype/results/round8/pilot_L3_results.md) | 第八輪 L3 試跑結果（第 1–5 組，10 份） |
| [results/round8/pilot_L3b_results.md](compassionate-cerf-mtrype/results/round8/pilot_L3b_results.md) | 第八輪 L3b 試跑結果（第 3 版遮蔽規則，第 1–5 組，10 份） |
| [results/round8/swap_results.md](compassionate-cerf-mtrype/results/round8/swap_results.md) | 第八輪交換身分測試結果（protocol 第 10 節） |
| [results/round9/results.md](compassionate-cerf-mtrype/results/round9/results.md) | 第九輪結果：模型認不出的小公司（3 對 3） |

### beautiful-thompson-aqsxc0

2026-11-10，「禁止上網」提示詞 vs 隔離環境測試

| 文件 | 標題 |
|---|---|
| [results/websearch_check/audit_round7_round8.md](beautiful-thompson-aqsxc0/results/websearch_check/audit_round7_round8.md) | 第七、八輪評分 agent 上網稽核（2026-11-04） |
| [results/websearch_check/summary.md](beautiful-thompson-aqsxc0/results/websearch_check/summary.md) | 「不要上網搜尋」遵守測試 |
| [results/websearch_models/README.md](beautiful-thompson-aqsxc0/results/websearch_models/README.md) | 實驗 F：提示詞禁止 vs 隔離環境（判讀，2026-11-10） |
| [results/websearch_models/protocol.md](beautiful-thompson-aqsxc0/results/websearch_models/protocol.md) | 提示詞禁止 vs 隔離環境：各模型會不會上網（預先登錄，2026-11-10） |
| [results/websearch_models/summary.md](beautiful-thompson-aqsxc0/results/websearch_models/summary.md) | 提示詞禁止 vs 隔離環境：各模型的上網嘗試 |

### focused-bell-hpvx6u

2026-11-17，時間外樣本理由分類、AAER 全文預先登錄草稿、主題 1 反例文獻

| 文件 | 標題 |
|---|---|
| [results/aaer_10k/protocol.md](focused-bell-hpvx6u/results/aaer_10k/protocol.md) | 時間內 AAER 41 對：整份 10-K 評分，依「模型是否記得結果」分層（預先登錄草稿） |
| [results/lit_topic1/README.md](focused-bell-hpvx6u/results/lit_topic1/README.md) | 題目 1 的反例檢索：「LLM 讀年報的增益，只出現在它不了解的公司」有沒有人做過 |
| [results/oot_prior402/README.md](focused-bell-hpvx6u/results/oot_prior402/README.md) | 時間外樣本（27 對）：問題公司在訓練截止前是否已有 8-K Item 4.02 |
| [results/oot_prior402/run1_reason_types.md](focused-bell-hpvx6u/results/oot_prior402/run1_reason_types.md) | 時間外 27 家問題公司：MEM 第 1 次執行的理由分類 |

### exciting-mendel-6b63hr

2026-11-03，反事實先導（刪除／插入舞弊線索）

| 文件 | 標題 |
|---|---|
| [results/counterfactual_pilot/protocol.md](exciting-mendel-6b63hr/results/counterfactual_pilot/protocol.md) | 反事實與遮蔽前後對照先導（單一公司：Revolution Lighting FY2017）— 預先登錄 |
| [results/counterfactual_pilot/protocol_controls.md](exciting-mendel-6b63hr/results/counterfactual_pilot/protocol_controls.md) | 反事實插入：對照公司（第二部分）— 預先登錄 |
| [results/counterfactual_pilot/review.md](exciting-mendel-6b63hr/results/counterfactual_pilot/review.md) | 反事實與遮蔽前後對照先導：結果（Revolution Lighting FY2017） |
| [results/counterfactual_pilot/review_controls.md](exciting-mendel-6b63hr/results/counterfactual_pilot/review_controls.md) | 反事實插入：對照公司（第二部分）結果 |

### brave-hamilton-6raj32

2026-11-24，Opus 隔離記憶實驗包

| 文件 | 標題 |
|---|---|
| [mem_isolated_opus_periods/README_run.md](brave-hamilton-6raj32/mem_isolated_opus_periods/README_run.md) | 在另一個環境跑 Opus 5.5：名單 A–F（30 次請求） |
| [mem_isolated_opus_periods/protocol.md](brave-hamilton-6raj32/mem_isolated_opus_periods/protocol.md) | Opus 5.5 依 AAER 公告日分段：離截止日近的案子是否記得比較少（預先登錄，2026-11-24） |

### cross-country-cases-1201

2026-12-01，美國、中國、台灣執法資料報告

| 文件 | 標題 |
|---|---|
| [reports/cross-country-enforcement-data.md](cross-country-cases-1201/reports/cross-country-enforcement-data.md) | 美國、中國、台灣的財報舞弊執法案件：樣本能不能變大 |

### lucid-mayer-8b98ae

2026-11-17，實驗室電腦重跑實驗 A 的交接

| 文件 | 標題 |
|---|---|
| [results/handoff_experiment_A_lab.md](lucid-mayer-8b98ae/results/handoff_experiment_A_lab.md) | 交接：在實驗室電腦重跑「實驗 A：第八輪 MEM 隔離重跑」 |
