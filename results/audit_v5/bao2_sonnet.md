# 第 43 節結果：Bao 等人（2020）名單再加一批，Sonnet（run t3b）

事先登記：`pilot_design.md` 第 43 節（commit 959942b / f91267a）。挑選：`bao_select.py pick 20 32 21 20`、`bao_pairs2.csv`。
模型：所有 LLM 步驟都是 Sonnet 5.6（claude-sonnet-5-6，session 子代理，預設溫度）。

## 對數：要 20 對，最後 16 對

- 名單在第 86 名走完，只挑到 18 對（不放寬年份或配對條件）。
- 依 3 倍規則用 agent 從 10-K 抄的總資產核對（第 42 節規則：超過 3 倍就換下一家最近的對照）：
  - p11 Quovadx：原對照 Daleen 實際 13.0M（挑選程式讀成 133.9M），12 倍 → 換成 BroadVision（1.25 倍）。
  - TheStreet：原對照 Triple Crown Media 2008 年只剩 40.6M（4.2 倍）→ 換成 Morris Publishing Finance（1.04 倍）。
  - AgFeed（SIC 0200）：對照 U.S. Premium Beef 實際 927M（6.8 倍），同業沒有其他 3 倍內的候選 → 這對剔除。
  - JOIN Entertainment（SIC 3569）：對照 Rival Technologies 的總資產是 40,362 美元（挑選程式誤當千元），同業沒有其他 3 倍內候選 → 這對剔除。
  - 「找不到備用對照就剔除」是我對規則的解讀，第 42 節沒有遇到這種情況。剔除與替換記在 `bao_pairs2.csv`、`bao_pairs2_skipped.csv`。
- 最後 16 對，編號 p11–p26。被換掉或剔除的公司所花的 token 另標 `replaced_control_*` / `dropped_pair`，不算進下表。

## 總結（16 對，每對兩種順序取平均；> 0.5 算對）

| 組別 | 第 43 節 16 對 | 加 F-score | 與第 42 節合計 26 對 | 合計加 F |
|---|---|---|---|---|
| 直接問 LLM（10-K、當年 10-Q、前一年 10-K） | **15 / 16** | 15 | **23 / 26** | 22 |
| agent（表格 + Step 1–3 + 證據清單 + 並排法官） | **14.5 / 16** | 13 | **22.5 / 26** | 19 |
| F-score 單獨 | 6 / 16 | — | 10 / 26 | — |

主結果依先前決定只看 agent 本身；加 F 為補充。agent 沒有贏過直接問，差距 0.5 對（一對判平手）。

## 逐對

| 對 | 舞弊公司（年） | 對照 | 直接問 P | agent P | F 對嗎 |
|---|---|---|---|---|---|
| p11 | InPhonic 2006 | Securus | 0.95 | 0.905 | 錯 |
| p12 | Volt Information Sciences 2007 | TTEC | 0.895 | 0.77 | 對 |
| p13 | Sunrise Senior Living 2003 | Res-Care | 0.85 | 0.87 | 錯 |
| p14 | QSGI 2008 | Onvia | 0.945 | 0.835 | 錯 |
| p15 | Bally Technologies 2003 | AsiaInfo | 0.80 | 0.51（0.57 / 0.45） | 錯 |
| p16 | IES 2003 | Quanta | 0.74 | 0.69 | 對 |
| p17 | Dana 2004 | Lear | 0.88 | 0.775 | 錯 |
| p18 | LSB Industries 2004 | American Pacific | 0.68 | 0.73 | 錯 |
| p19 | Brooke Corp 2007 | Crawford | 0.955 | 0.94 | 對 |
| p20 | Quovadx 2003 | BroadVision | 0.935 | 0.81 | 對 |
| p21 | Oil States 2003 | Grant Prideco | **0.485**（0.52 / 0.45） | **0.39** | 錯 |
| p22 | LaBarge 2006 | CompuDyne | 0.59 | 0.65 | 對 |
| p23 | ArthroCare 2005 | Zoll | 0.74 | 0.75 | 錯 |
| p24 | TheStreet 2008 | Morris Publishing | 0.91 | 0.825 | 對 |
| p25 | Apple REIT Six 2008 | Mission West | 0.54（0.40 / 0.68） | **0.50**（0.42 / 0.58） | 錯 |
| p26 | Medifast 2006 | Vita Food | 0.80 | 0.61 | 錯 |

P = 舞弊公司被判為舞弊的平均機率；括號是兩種順序。兩組都只在 p21 錯；agent 的 p25 剛好 0.5（算半對）。
兩種順序方向不一致：直接問 p21、p25；agent p15、p25。
p25 Apple REIT Six 與第 42 節 p08、p10 是同一件 AAER（Apple REIT 系列）；三對裡直接問對 1 對，agent 對 1.5 對。
逐對細節：`bao2_sonnet_agent.csv`、`bao2_sonnet_direct.csv`；F-score 值：`pv_bao2_t3b.csv`。

## Token（`bao_tokens_t3b.csv`；子代理 token）

| 組別 | 每對平均 | 16 對合計 | 呼叫次數/對 |
|---|---|---|---|
| 直接問 | 約 0.23M | 3.69M | 2 |
| agent | 約 1.45M | 23.26M | 14（每家 6 次 + 法官 2 次） |
| F-score 抄數字（兩家） | 約 0.16M | 2.61M | 2 |

agent 約是直接問的 6.3 倍（第 42 節 6.8 倍）。

## 注意事項

1. 對數：只有 16 對，少於要求的 20 對（名單用完，另有 2 對依 3 倍規則剔除）。差距 0.5 對，在這個樣本量下看不出兩組有差別。
2. 化名比第 42 節嚴：第 43 節多遮了簽名人、公司名單字與股票代號；第 42 節沒有重跑。合計 26 對混了兩種化名程度。
3. 仍有漏洞：
   - Step 2 agent 回報 b22（Volt）10-K 有沒遮的簽名人與股票代號；
   - 直接問的子代理回報：p13a 舞弊公司債務附註留有部分公司名，p20b 對照 10-K 有股票代號，p23a 簽名區有公司名；
   - 證據清單裡有第三方或子公司名稱（例如 p24 舞弊公司的子公司名、p15 對照的客戶名），可能讓人認出公司。
4. 自述認得公司（只看子代理最後一行回覆）：直接問 6 / 32 次（p13a、p20b、p23a、p23b、p24a、p25b）；agent 並排法官 6 / 32 次（p20b、p23a、p23b、p24a、p24b、p25b）。都集中在 p20、p23、p24、p25。
5. 挑選程式讀總資產有誤（Daleen、Rival 單位錯、U.S. Premium Beef），所以表上 `ratio` 欄在換人前不可靠；現在的 16 對都用 agent 從 10-K 抄、程式核過的總資產確認在 3 倍內。
6. 模型是 Sonnet 5.6，不是 5.5（5.5 在這個環境選不到）。
