# FraudDebate-Agent（Yue 等 2026）重現：在 Bao 配對上和直接問 LLM 比較

原文：Mathematics 14(15):2695，doi 10.3390/math14152695。程式未公開，以下依原文文字描述重建。

## 結果（12 對：兩家都在 Bao 公開 Compustat 資料裡的 Bao 配對；> 對照算對）

| 方法 | 12 對答對 |
|---|---|
| 直接問 LLM（Sonnet 5.6，第 42–43 節） | 11 |
| 你的 agent（第 42–43 節） | 11 |
| F-score | 5 |
| FraudDebate：數字 agent（XGBoost） | 6 |
| FraudDebate：MD&A 文字 agent（只 9 對兩家都有 MD&A） | 2 / 9 |
| FraudDebate：兩個 LLM 執行者辯論 | 7 |
| FraudDebate：整套合併 | 5 |

- 執行者自稱認出公司的 4 對（p05 p13 p17 p23）拿掉後剩 8 對：整套 4、辯論 4、直接問 7。
- 大樣本（FY2003–08 全部公司年度）：數字 agent AUC 0.679（原文 XGBoost 0.738）；文字 agent 0.697（原文 FinBERT 0.703）。
- 辯論：24 家兩個執行者第一輪差距都 < 0.1，依原文規則（ε = 0.1）第一輪就停。
- Token：48 次 Sonnet 子代理呼叫，約 2.0M（每對約 0.17M，大多是每次呼叫的固定開銷）。

## 和原文不同之處
1. 同業 agent 沒做：Bao 公開資料沒有產業代碼（原文消融拿掉同業只掉 0.013）。
2. 文字 agent：FinBERT 換成雜湊詞頻 + 100 維 SVD；LM 語氣、前後年新穎度照做；用邏輯迴歸當評分頭（原文為 focal loss 訓練的小網路）。
3. 合併權重：原文用 focal loss 在標籤上訓練；這裡無法在訓練樣本上跑 LLM，改為等權平均 logit，矛盾扣分係數 ρ = 0.5 固定。
4. 事實核對：原文用 DeBERTa NLI；這裡只檢查引用的證據編號存在。
5. LLM：原文 GPT-4-turbo / Llama-3-70B；這裡 Sonnet 5.6（和直接問組同一模型）。執行者提示詞為重建版（`experiment/fraud_debate/executor_prompt.md`）。
6. MD&A 句子中的公司名與非字典專有名詞已遮蔽（第一次未遮蔽的輸出保留在 `llm_unmasked/`，不計分）。
7. 只有 12 對：Bao 資料以 gvkey 記錄，用 10-K 總資產/營收對應；銀行與 REIT 不在資料中。

## 檔案
- `bao_pairs_gvkey.csv`：配對與 gvkey 對應
- `quant_pairs.csv`、`narrative_pairs.csv`、`narrative_sentences.json`、`packets/`、`llm/`、`fused_pairs.csv`
- 程式：`experiment/fraud_debate/`（quant.py、edgar_mdna.py、narrative.py、packets.py、fuse.py）
