# UMAR（Wang 等 2026，arXiv 2606.15640）重現：財報重編預測，和直接問 Sonnet 比較

## 結果（2023 年測試）

主標籤（嚴格）：10-K 申報之後、會計年度結束 2 年內才發 8-K Item 4.02。

| 方法 | 全部 632 筆（20 筆重編）AUROC | 和 Sonnet 同一批 92 筆（18 筆重編）AUROC |
|---|---|---|
| 直接問 Sonnet 5.6（一次讀 MD&A + 財務數字 + CAM） | – | **0.903** |
| UMAR（三模組 + Dempster–Shafer） | 0.654 [0.51, 0.78] | 0.682 |
| 平均合併（不用 D–S） | 0.652 | 0.682 |
| 財務比率模組（XGBoost） | 0.631 | 0.662 |
| MD&A 文字模組（FinBERT + LM + GBM） | 0.527 | 0.556 |
| CAM 模組（FinBERT + 前後年相似度 + 邏輯迴歸） | 0.654 | 0.687 |
| XGBoost 全部特徵 | 0.643 | 0.676 |

寬鬆標籤（原文寫法：會計年度結束 2 年內有 4.02，不論是否早於 10-K）：UMAR 0.681（640 筆，28 筆重編）；同 100 筆 Sonnet 0.874、UMAR 0.677。

原文：UMAR 0.782、單一 GPT-4o 0.695、XGBoost 0.738、邏輯迴歸 0.672。

## 解讀
- UMAR 的三個 agent 是用標籤訓練的分類器（GBM / XGBoost / 邏輯迴歸），不是 LLM。
- 用公開資料重建，UMAR 只到 0.65–0.68，和原文邏輯迴歸差不多，低於原文 0.782；D–S 合併和簡單平均幾乎一樣（原文說差 0.024）。
- 直接問 Sonnet 在同一批公司上明顯較高（0.87–0.90）。原文「agent 贏直接問」在這裡不成立。
- 注意：Sonnet 遮名後仍自稱認出 95/100 家（`sonnet_out/*.json` 的 recognized）。不能完全排除記憶；但 4.02 在 2025 年之後才發的 9 家，AUC 0.966，比 2024 年發的 9 家（0.840）還高，且分數多半很低（重編公司 0.02–0.22），不像直接照記憶作答。
- 標籤漏題：156 筆重編中 35 筆的 4.02 早於該年 10-K 申報，10-K 裡已寫出重編（例：Shake Shack、Calumet），模型等於看到答案。主結果已排除。

## 財報重編 vs AAER 舞弊
- 本樣本 2019–23 大型加速申報公司，4.02 重編率 1.8%（原文用 Audit Analytics，8.2%，可能含小 r 修正）。
- 2023–26 AAER 案件中落在樣本內的 3 件：Latch FY2021 有 4.02（標 1）；HF Foods FY2019 的 4.02 在 2023-01，超過 2 年（標 0）；Travel + Leisure FY2019 沒有 4.02（標 0）。重編和舞弊只部分重疊。

## 和原文不同之處
1. 標籤：EDGAR 8-K Item 4.02（submissions JSON 的 items 欄），不是 Audit Analytics。
2. 財務：SEC XBRL companyfacts 自算 30 個比率，不是 Compustat 28 個。
3. 樣本：float ≥ 7 億美元（XBRL EntityPublicFloat）、排除 SPAC（SIC 6770）；每年 640 筆，含全部重編。
4. FinBERT（ProsusAI/finbert）平均池化：MD&A 取 4 段各 256 token，CAM 取前 512 token；再 PCA（32 / 16 維）。
5. 直接問：Sonnet 5.6 子代理，每家一次，MD&A 截前 60,000 字元，公司名與 ticker 遮蔽（`experiment/umar/packets.py`，ticker 大小寫敏感比對，避免 "are" 錯誤）。100 次呼叫約 7.2M token（每次約 72k，大多是固定開銷）。

## 檔案
- 程式：`experiment/umar/`（universe.py、firmyears.py、fetch_docs.py、facts.py、ratios.py、text_feats.py、umar.py、packets.py、direct_prompt.md）
- `sample3200.csv` 樣本與標籤；`strict_pos.json` 嚴格標籤；`ratios.csv`；`scores_strict.csv` / `scores_all.csv` 各模組分數；`key.csv` + `sonnet_out/` Sonnet 輸出
- 10-K 文字與 FinBERT 向量未進 git（太大），可用程式重抓。
