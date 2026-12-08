# 個案：Costco 的 SEC 審閱意見，從 10-K 到結案

小測試（`../small_test/`）五家之一。對照的文件包括：FY2023、FY2024、FY2025 三份 10-K，SEC 的 5 封信，以及 Costco 的 5 封回函。信件全文在本資料夾（`sec_*.txt`、`costco_*.txt`）。

10-K 的 EDGAR 編號：
- FY2023：0000909832-23-000042
- FY2024：0000909832-24-000049
- FY2025：0000909832-25-000101

## 時間線

| 日期 | 事件 |
|---|---|
| 2024-10-09 | FY2024 10-K 申報（會計年度結束於 2024-09-01） |
| 2025-03-19 | SEC 第一封信：只審財務報表與相關揭露，5 條意見 |
| 2025-03-21、04-15 | Costco 兩次申請延期，最後期限 4/21 |
| 2025-04-21 | Costco 回函；Citibank 金額等數字依 Rule 83 申請保密，公開版本中已遮蔽 |
| 2025-05-12 | SEC 第二輪：1 條，針對第 1、3 條，要求在揭露中說明方法的理由 |
| 2025-05-15 | Costco 承諾在下一份 10-K 修改 |
| 2025-05-20 | SEC 結案 |
| 2025-10-08 | FY2025 10-K 申報，照承諾修改 |
| 2026-03-04 | SEC 審 FY2025 10-K：2 條（營業現金流分析、CODM 如何使用分部指標） |
| 2026-03-23 | Costco 回函，承諾日後修改；03-26 結案 |

從第一封信到結案約兩個月。

## 五條意見逐條看

「三組預測」指小測試的 LLM（整份 10-K）、AGENT（檢索加先例信函）、NAME（只給公司名稱與產業），以及評審給的配對等級。

### 1. 會員續約率怎麼算（Item 1 Membership）

- **10-K 原文**：「Our renewal rate ... is a trailing calculation that captures renewals during the period seven to eighteen months prior to the reporting date.」這段在 FY2023 與 FY2024 一字不差。
- **SEC 問**：為什麼用這個期間。
- **Costco 回**：2014 年 1 月 22 日 SEC 對 FY2013 10-K 就問過同樣的問題，當年的回覆 SEC 沒有追問。這次再解釋一次：多數會員在到期前續約，晚續約的大多在到期後六個月內，所以把最近六個月到期的會員排除在分母之外。
- **後續**：SEC 第二輪要求把這套理由寫進揭露。FY2025 10-K 新增：「Memberships that have an expiration date in the six months prior to the end of our reporting period are excluded from this calculation ... the vast majority of those who renew late do so within six months of expiration.」
- **三組預測**：三組都具體命中，且都排在第 4 到第 6 名。

### 2. 會員人數表是時點數還是期間數

- **10-K 原文**：「Our membership was made up of the following」，沒有寫「at the end of」。
- **SEC 問**：釐清是時點還是期間。
- **Costco 回**：是年底時點數，日後照改。FY2025 改成「Membership at the end of 2025, 2024, and 2023」。
- **三組預測**：沒有一組提到這點。評審給 LLM 部分命中，但 LLM 那條其實沒有談時點或期間，這個判定偏寬。

### 3. 會員人數為什麼包含 12 個月內沒續約的人

- **10-K 原文**：「Our membership counts include active memberships as well as memberships that have not renewed within the 12 months prior to the reporting date.」自 2020 年起都這樣寫。
- **SEC 問**：這樣計算的依據。
- **Costco 回**：很多人晚續約，續約時間受季節、促銷和新店開幕影響；內部報表也用同一口徑。FY2025 補了一句：「These expired memberships make up a small percentage of these membership counts, and many of them are subsequently renewed.」
- **三組預測**：只有 LLM 引用了這句原文（它的第 6 名），評審給部分命中。另外兩組都沒提。

### 4. MD&A 沒有量化營收與費用變動的原因

- **10-K 原文（FY2024）**：「The improvement was attributable to an increase in comparable sales and sales at new warehouses ..., partially offset by the impact of one less week of sales.」
- **值得注意**：FY2023 同一句寫的是「an increase in comparable sales **of 3%**」。FY2024 反而拿掉了數字，比前一年更不量化。
- **SEC 問**：依 Reg S-K Item 303(b)(2) 量化各因素，以及價格與數量各自的影響。這是 SEC 最常見的意見類型之一。
- **Costco 回**：附上改寫範例，例如「comparable sales [of $12,141 or 5%]」。FY2025 改為「comparable sales of $14,788 or 6% ... increases of 5% in shopping frequency and approximately 1% in average ticket」。
- **三組預測**：三組都具體命中，連 NAME 都排第 1 名，這是範本型意見。

### 5. 來自 Citibank 的收入

- **10-K 原文**：「The Company receives various forms of consideration from Citibank, including a royalty on purchases made on the card outside of Costco.」FY2023、FY2024、FY2025 三年一字不差。
- **SEC 問**：三年加最近一季的 Citibank 收入金額、直接成本，以及在營收細分表裡歸在哪一類。
- **Costco 回**：金額與成本申請保密不公開；這筆收入歸在「Warehouse Ancillary and Other Businesses」。SEC 沒有追問，揭露也沒有改。
- **三組預測**：沒有一組提到 Citibank 或聯名卡。三組都有一條「Ancillary 類別太粗、應再細分」，評審都給部分命中。
- **小結**：這條是真正針對這家公司的意見。觸發點從 10-K 文字看不出來，因為原文多年沒變。

## 2026 年的第二次審閱：一條一年前的「誤報」後來成真

FY2025 10-K 收到兩條意見。其中現金流那條，三組在預測 FY2024 時都已經列出，但當時被算成沒命中；分部那條則沒有一組真正預測到：

| 2026 年的意見 | 一年前的預測 |
|---|---|
| 營業現金流分析只是重述現金流量表（Item 303、Release 33-8350） | LLM 第 5 名「Operating cash flow analysis is generic」、AGENT 第 8 名「Boilerplate cash flow analysis」、NAME 第 7 名 |
| 分部附註沒說 CODM 如何使用營業利益（ASC 280-10-50-29(f)） | 沒有。三組的分部預測談的是分部彙總或 MD&A 分部分析，沒有一條問 CODM 如何使用指標 |

- **現金流**：這段文字在 FY2023、FY2024、FY2025 三份 10-K 幾乎相同，SEC 到第三年才提出。
- **分部**：這條和 Copart 收到的第 1 條幾乎同一句話。Costco 的 FY2025 是適用 ASU 2023-07 後的第一份年報，所以 FY2024 時還不會有這條。

## 對實驗設計的啟示

1. **意見的觸發點至少有三種**，預測方法要分別對付：
   - **揭露退步**（第 4 條）：要和前一年 10-K 比對才看得出來。目前三組都只看當年。
   - **老問題重提**（第 1 條）：SEC 2014 年就問過。公司自己過去的意見函是有用的輸入，目前 AGENT 的先例庫只放其他公司的信。
   - **當期審閱重點**（第 4 條、2026 年兩條）：範本就能猜中，所以 NAME 也能命中。
2. **「沒命中」不一定是預測錯**：SEC 每次只挑幾條、而且常限定只審財務報表，同一段文字可能隔年才被問。只用當次信件算精確度，會把「之後才問」當成誤報。可以考慮把下一次審閱的意見也納入評分，或另外報告。
3. **真正難的是第 5 條這類**：原文不變、從 10-K 看不出為何此時被問，三組都沒中。要拉開 LLM 與 NAME 的差距，得靠這類意見；第 2、3 條這種需要細讀原文的小地方，也只有 LLM 碰到邊。
4. **評審抽查**：Costco 的 15 個配對判定中，第 2 條給 LLM 的部分命中偏寬，其餘大致合理。
