# 第 42 節結果：Bao 等人（2020）名單 10 對，Sonnet（run t3b）

事先登記：`pilot_design.md` 第 42 節（commit a213d17）。挑選：`bao_select.py`、`bao_pairs.csv`。
模型：所有 LLM 步驟都是 Sonnet 5.6（claude-sonnet-5-6，session 子代理，預設溫度）。

## 總結（10 對，每對兩種順序取平均；> 0.5 算對）

| 組別 | 對數 | 加 F-score |
|---|---|---|
| 直接問 LLM（10-K、當年 10-Q、前一年 10-K） | 8 / 10 | 7 / 10 |
| agent（表格 + Step 1–3 + 證據清單 + 並排法官） | 8 / 10 | 6 / 10 |
| F-score 單獨 | 4 / 10 | — |

主結果依先前決定只看 agent 本身；加 F 為補充。

## 逐對

| 對 | 舞弊公司（年） | 對照 | 直接問 P | agent P | F 對嗎 |
|---|---|---|---|---|---|
| p01 | SOYO 2007 | Craftmade | 0.95 | 0.885 | 對 |
| p02 | GLG Partners 2008 | Federated | 0.685 | 0.715 | 錯 |
| p03 | Hansen Medical 2008 | MAKO | 0.94 | 0.77 | 對 |
| p04 | Excelligence 2004 | Varsity Group | 0.825 | 0.71 | 錯 |
| p05 | RiceBran 2007 | Penford | 0.965 | 0.96 | 對 |
| p06 | Bancinsurance 2003 | Chandler USA | 0.72 | **0.475** | 錯 |
| p07 | UCBH 2008 | CapitalSource | 0.905 | 0.76 | 對 |
| p08 | Apple REIT Seven 2008 | Education Realty | **0.435** | 0.60 | 錯 |
| p09 | Commonwealth Bankshares 2008 | Ames National | 0.90 | 0.775 | 錯 |
| p10 | Apple REIT Eight 2008 | Medical Properties | **0.20** | **0.32** | 錯 |

P = 舞弊公司被判為舞弊的平均機率。兩組的兩種順序判斷方向都一致，只有 agent 的 p06（0.55 / 0.40）不一致。
p08 與 p10 是同一件 AAER（Apple REIT 系列，關係人交易）；兩組都在 p10 錯。
逐對細節：`bao_sonnet_agent.csv`、`bao_sonnet_direct.csv`；F-score 值：`pv_bao_t3b.csv`。

## Token（`bao_tokens_t3b.csv`；子代理 token，每次呼叫含約 5–6 萬固定開銷）

| 組別 | 每對平均 | 10 對合計 | 呼叫次數/對 |
|---|---|---|---|
| 直接問 | 約 0.20M | 1.96M | 2 |
| agent | 約 1.34M | 13.35M | 14（每家 6 次 + 法官 2 次） |
| F-score 抄數 | 約 0.17M | 1.73M | 2 |

agent 約為直接問的 6.8 倍。另有 0.46M 花在被換掉的對照（Old National），不計入。

## 注意事項

- 模型是 Sonnet 5.6，不是 5.5（這裡選不到 5.5）。
- 自述「可能認得」：agent 法官 20 次中 5 次（p03a、p03b、p07b、p08b、p09b），另 p07a 指出證據裡有一個未化名的第三方名稱；直接問 20 次中 3 次（p06a、p07b、p10b）。
- 樣本偏 2008 年（6/10）；2003–2008 的案件可能在模型訓練資料裡。
- p09 對照依規則更換：原對照 Old National 經 size agent 讀到總資產是舞弊公司的 7.26 倍（超過 3 倍），改用下一個最近的 Ames National（1.3 倍），換之後才建資料庫。
- 化名補漏時機：b12 的姓氏外洩發生在 Step 1–2 期間；姓氏規則在 Step 2 之後補到全部 20 家資料庫（b17 在 Step 1 之後，b19 在任何步驟之前）。
- p08b 的直接問子代理列出了資料夾裡的檔名（未開啟），超出任務範圍。
