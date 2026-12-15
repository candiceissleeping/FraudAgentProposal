# EDINET-Bench 後續研究補查（2026-12-01）

要回答的問題：有沒有人已經在 EDINET-Bench 的舞弊偵測任務上做過 AI agent，或拿到比論文最佳 LLM（0.73）更高的成績？

查證層級的寫法：**全文** = 讀過全文並找到該數字所在的句子或表格；**摘要** = 只讀到摘要；**片段** = 只有搜尋結果的片段；**未能查證** = 打不開。

## 結論

| 問題 | 結論 | 把握程度 |
|---|---|---|
| (a) 有沒有人在 EDINET-Bench 舞弊任務上做過 agent（多 agent、會用工具、會檢索） | **沒找到** | 有索引的英文文獻：中到高。日本國內研討會（言語處理學會、人工知能學會 SIG-FIN）：低，因為網站在這個環境打不開 |
| (b) 有沒有 LLM 或 agent 的 ROC-AUC 高於 0.73 | **沒找到** | 同上 |
| (b') 有沒有任何方法高於論文最佳傳統模型（隨機森林 0.75） | **找到一筆，未經同儕審查**：Hugging Face 上一張匿名模型卡，XGBoost 自稱 0.7833 | 數字可由它公開的預測檔重算出來；但信賴區間與 0.75 重疊，選模過程無法查核 |
| (c) 有沒有人批評這個基準的標籤或建構方式 | **找到三筆**，都不是正式期刊或會議論文 | 其中兩筆的關鍵數字已用公開資料重算確認 |

## 論文本身的數字（對照 arXiv v2 全文表 6）

| 模型 | 輸入 | ROC-AUC | MCC | 查證 |
|---|---|---|---|---|
| Claude 3.5 Sonnet | 摘要+三表+文字 | 0.73 ± 0.02 | 0.32 ± 0.02 | 全文 |
| Claude 3.5 Sonnet | 摘要+三表（無文字） | 0.63 ± 0.03 | 0.18 ± 0.03 | 全文 |
| GPT-4o | 摘要+三表+文字 | 0.69 ± 0.01 | 0.29 ± 0.02 | 全文 |
| GPT-5 | 摘要+三表+文字 | 0.67 ± 0.01 | 0.07 ± 0.04 | 全文 |
| Claude 3.7 Sonnet | 摘要+三表+文字 | 0.67 ± 0.01 | 0.25 ± 0.02 | 全文 |
| Claude 3.5 Haiku | 摘要+三表+文字 | 0.67 ± 0.00 | 0.28 ± 0.02 | 全文 |
| o4-mini | 摘要+三表+文字 | 0.61 ± 0.01 | 0.10 ± 0.05 | 全文 |
| 隨機森林（用訓練集訓練） | 只用摘要 | 0.75 | 0.38 | 全文 |
| 隨機森林 | 摘要+三表 | 0.75 | 0.38 | 全文 |
| 邏輯迴歸 | 只用摘要 | 0.68 | 0.17 | 全文 |
| XGBoost | 只用摘要 | 0.68 | 0.36 | 全文 |

註：隨機森林與 XGBoost 是 v2（2026-03）才加入的；v1（2025-06）只有邏輯迴歸。論文在 arXiv 摘要頁註明「Accepted to ICLR 2026」，Hugging Face 資料卡的引用格式也寫 ICLR 2026；OpenReview 頁面在這個環境打不開，沒有直接讀到。

## 在 EDINET-Bench 舞弊任務上有結果的後續研究

| 項目 | 做了什麼 | 是 agent 嗎 | 成績 | 查證 |
|---|---|---|---|---|
| Hugging Face 模型卡 `745H1N/edinet-fraud-xgboost`（2026-10，匿名，未審查） | XGBoost，20 個人工設計的財務特徵（含 Beneish 組成項），只用訓練集訓練 | 否 | 測試集 0.7833；作者自己的訓練集內分公司交叉驗證只有 0.7078；自述 95% 信賴區間約 ±0.06 | 全文（模型卡）。補查時用它公開的預測檔重算出 0.7833 |
| Kakimoto & Yanagisawa，arXiv:2610.27904（2026-10） | 微調一個 84 億參數的模型，只給表格 | 否 | 最佳單次 0.614；三次平均 0.547 | 全文 |
| GitHub `drag0sd0g/Ometsuke`（2026-09，個人專案，未審查） | 評測工具加資料集稽核；本地模型 qwen3.5 | 否 | 訓練集上 0.550 | 全文（README） |
| 矢野直・小川泰弘，言語處理學會 NLP2026 P1-11「会計不正検知におけるテキスト情報の役割」 | 據搜尋片段：比較只用數字、只用文字、兩者合併 | 否（據片段） | **不知道**，PDF 打不開 | 片段 |

## 引用了 EDINET-Bench、但在別的資料上做 agent 的研究

| 論文 | 實際用的資料 | 成績（不是 EDINET-Bench 上的） | 查證 |
|---|---|---|---|
| FraudDebate-Agent（Yue, Yang & Liu 2026，*Mathematics* 14(15):2695） | 美國 AAER 案件 | AUC 0.806 | 全文 |
| UMAR（Wang 等 2026，arXiv:2606.15640） | 美國 10-K 重編 | AUROC 0.782 | 全文 |
| CoffeeBench（Sugiura 等，arXiv:2606.16613，EDINET-Bench 原作者群） | 模擬的咖啡供應鏈，研究 agent 自己會不會做假帳 | 不適用 | 全文 |

原作者沒有發表 EDINET-Bench 的 agent 版或第二版（查到 2026-11 為止）。

## 對這個基準的批評（設計研究時必須處理）

| 來源 | 指出的問題 | 我們有沒有重算確認 |
|---|---|---|
| 矢野・小川，人工知能學會 SIG-FIN 第 37 回（2026-10），資料集 `tayano/edinet-fraud-testset` | 534 份舞弊標籤中有 112 份（約 21%）其實是「錯誤或其他訂正」，不是故意的舞弊。論文自己說誤標少於 5% | 資料卡全文；112/534 已用它公開的標籤檔確認。論文本身打不開（未能查證） |
| 同上 | 基準裡舞弊佔 49%，真實母體只有約 0.11%（21,620 份裡 24 份） | 資料卡全文 |
| Ometsuke README | 光用申報日期就有 0.635 的 AUC：舞弊要過幾年才被發現，所以舞弊樣本普遍比較舊 | 已確認方向：我們在訓練集上只用會計年度得到 0.59 |
| Ometsuke README | 訓練集裡有兩份以上年報的 105 家公司全部是舞弊。也就是「這家公司在資料集裡有別的年度」本身就洩漏答案 | 已確認：訓練集 150 家舞弊公司共 412 份，453 家非舞弊公司各 1 份 |
| Ometsuke README | 照公式算的 Beneish M 分數 AUC 0.438，比亂猜還差 | 已確認方向：我們在訓練集上算出 0.44 |
| Ometsuke README | 把前一年年報也給模型，沒有幫助（+0.001） | 未重算 |

## 查了哪些來源

| 來源 | 查法 | 結果 |
|---|---|---|
| Semantic Scholar 引用清單 | arXiv:2506.08762 的被引用清單 | 14 篇 |
| OpenAlex | 被引用清單、全文搜尋「EDINET-Bench」、8 組關鍵字 | 被引用 17 篇；合併去重後共 19 篇 |
| arXiv | 查詢 API 6 組關鍵字，加上搜尋頁 | 只能查標題與摘要，沒有全文搜尋 |
| Hugging Face | 搜尋 edinet 的模型、資料集、Space；標記使用這個資料集的模型 | 3 個模型、16 個資料集 |
| GitHub | 專案搜尋與程式碼搜尋「EDINET-Bench」 | 約 70 個專案逐一看過 |
| 一般網頁搜尋 | 13 組中英日文關鍵字 | 只有片段 |
| **打不開** | Google Scholar、OpenReview、言語處理學會（anlp.jp）、SIG-FIN、J-STAGE、CiNii、SSRN | 見下方「缺口」 |

用過的關鍵字：EDINET-Bench agent；EDINET-Bench fraud detection AUC；EDINET fraud LLM；Japanese financial statements fraud detection LLM agent；securities report fraud LLM；financial statement fraud agent benchmark；accounting fraud large language model Japan；EDINET-Bench 不正検知；EDINET-Bench エージェント；有価証券報告書 不正 LLM；会計不正検知。

## 缺口（照實列出）

| 缺口 | 影響 | 怎麼補 |
|---|---|---|
| 矢野・小川的兩篇日文論文打不開 | 這是最可能藏有「高於 0.73」數字或更完整批評的地方 | 使用者用瀏覽器開 `anlp.jp/proceedings/annual_meeting/2026/pdf_dir/P1-11.pdf` 與 J-STAGE，或把 anlp.jp、sigfin.org、jstage.jst.go.jp 加進這個環境的連線允許清單 |
| Google Scholar 打不開 | 可能漏掉沒被 Semantic Scholar 和 OpenAlex 收錄的引用 | 使用者自己在 Google Scholar 點「被引用」看一次 |
| OpenReview 打不開 | 看不到審查意見裡對標籤的批評 | 同上，用瀏覽器開 `openreview.net/forum?id=Dxns0cj15A` |
| 2026-11 的新論文可能還沒被索引 | 可能漏掉最近一個月的研究 | 口試前再查一次 |
