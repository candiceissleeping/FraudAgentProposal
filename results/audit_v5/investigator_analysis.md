# 調查員問題分析（2026-12-13，只分析，未改程式）

方法：對 19 家舞弊公司，把 SEC 指控拆成幾個「痕跡」，各寫一個關鍵字規則，量四件事：
1. 證據庫（揭露前的文件）裡有幾份文件、幾行提到它；
2. 調查員（scheme A–D）實際讀過的範圍蓋到其中幾行；
3. 有沒有用相關關鍵字搜尋；
4. 筆記本有沒有記到。
關鍵字比對很粗，只當線索，不是精確統計。v6s 那 8 家的查詢紀錄混了第七、八輪的重跑，命令數偏高。原始輸出：本檔最後。

## 一、讀了多少
四組調查員合起來，只讀了證據庫 0.9%–8.9% 的行數；連當年度 10-K 本身也只讀了 5%–36%（c055 例外，66%）。

| 公司 | 讀過的文件 / 全部 | 讀過的行數比例 | 當年 10-K 讀過比例 |
|---|---|---|---|
| c004 | 17/84 | 0.9% | 5% |
| c050 | 10/135 | 0.9% | 8% |
| c010 | 9/88 | 1.5% | 8% |
| c047 | 15/105 | 1.9% | 14% |
| c019 | 12/92 | 3.3% | 22% |
| c040 | 11/41 | 4.8% | 26% |
| c031 | 13/37 | 8.9% | 36% |

## 二、逐案：痕跡在不在、有沒有被找到
（「在」= 證據庫有；「讀」= 讀到的行數；「記」= 筆記本筆數）

| 公司 | SEC 指控的關鍵痕跡 | 在 | 讀 | 搜尋 | 記 | 判定 |
|---|---|---|---|---|---|---|
| c040 | Polymer Additives 事業部 | 28 份 / 72 行 | 5 | 0 | 0 | 在庫裡，沒看事業部層級 |
| c056 | 附買回協議 | 6 份 / 11 行 | 0 | 0 | 0 | 在庫裡，沒搜、沒讀 |
| c056 | 房貸子公司交易利得 | 21 份 / 309 行 | 5 | 0 | 0 | 同上 |
| c029 | 應收帳款轉讓 | 12 份 / 72 行 | 0 | 0 | 0 | 在庫裡，沒搜、沒讀（再保險有記到） |
| c007 | 關係企業間（intercompany） | 4 份 / 4 行 | 0 | 0 | 0 | 痕跡很少，沒讀到 |
| c047 | VSOE（軟體收入認列） | 26 份 / 171 行 | 9 | 0 | 0 | 在庫裡，清單沒有收入政策測試 |
| c027 | 區域收入、附帶條件 | 49 份 / 798 行 | 10 | 0 | 0 | 沒有區域層級測試 |
| c055 | 土地選擇權實體的合併 | 30 份 / 313 行 | 50 | 0 | 0 | 讀到了，但清單沒有「合併範圍」測試 |
| c016 | 獎金連結 EPS 目標 | 8 份 / 102 行 | 0 | 0 | 0 | 那一輪沒有 D 組，沒搜 |
| c019 | 公允價值、市場資料 | 36 份 / 1,248 行 | 12 | 0 | 1 | 清單沒有資產減損測試 |
| c050 | 保證人回收、估價 | 57 份 / 190 行 | 3 | 0 | 0 | 主問題（減損放款）有記 8 筆，手法細節沒追 |
| c004 | 估價（appraisal） | 34 份 / 176 行 | 2 | 2 | 0 | 搜了但沒記 |
| c010 | 估價（appraisal） | 9 份 / 54 行 | 3 | 1 | 0 | 搜了但沒記 |
| c031 | 呆帳準備 | 4 份 / 4 行 | 1 | 1 | 0（另有應收帳款紀錄） | 痕跡少，金額被縮小 |
| c058 | 海外不當付款 | 0 | 0 | 0 | 0 | 證據庫本來就沒有 |
| c042、c023、c008、c001、c059 | 主要痕跡 | 有 | 有 | 有 | 有 | 找到了 |

## 三、對照公司為什麼被誤判
- **同一種病**：c035、c014（陷入困境的銀行）、c043、c012（準備下降）：紅旗類型和舞弊公司一樣，而且在困境公司很常見。
- **已揭露、有正當理由的事**：n016 採用新會計準則（SOP 98-1）、c014 自己向 SEC 說明並更正的錯誤，被當成紅旗。
- **小公司、小金額**：n059 一筆約 10 萬的 Q4 收入，比例上看起來大。
- 共同點：調查員只看一家公司，不知道這個症狀在正常同業裡多常見。

## 四、根本問題
1. **照清單打勾，不是在調查**：時間花在計算清單上的指標，只讀了很小一部分文件；清單外的東西幾乎不搜、不讀。
2. **清單有大缺口**：資產減損、事業部或子公司層級、收入認列政策（VSOE、多元素合約）、合併範圍（VIE、選擇權實體）、關係企業間往來。
3. **搜尋字只來自清單**：附買回、應收轉讓、intercompany、VSOE 都在庫裡，但沒有人搜。
4. **金額照測試公式算，不是照問題本身算**（c019、c031）。
5. **沒有同業基準**：不知道症狀多常見，所以困境中的正常公司一樣被標紅旗。
6. **有些案件在財報上本來就看不到**（c058，c056 也接近），這些應該從樣本排除或另外標示。

## 五、改法（建議，尚未實作）
1. **補測試**：資產減損（長期資產、租賃設備、商譽、投資）、事業部或子公司逐一比較（毛利、存貨、應收相對公司整體的變化）、收入認列政策、合併範圍、關係企業間往來。
2. **加一位開放式調查員**：不給清單，要求逐節讀完當年 10-K 的附註與 MD&A（設定覆蓋率下限，例如 80%），列出所有不尋常的項目和金額；清單外的發現也要能提出。
3. **金額照問題估**：要求以整個科目規模估上下限，而不是套用單一比率。
4. **同業基準率**：同樣的指標在 5–10 家同業上也算一遍，報告百分位；紅旗只有在同業中罕見時才算強。第五輪已有基準率工具可以延伸。
5. **樣本標示**：先檢查 SEC 指控在證據庫有沒有痕跡；沒有的案件（如 c058）單獨報告，不和可偵測的案件混算。
```
== c004 (v6s) cmds/agent {'scheme_B': 68, 'scheme_A': 33, 'scheme_C': 45}
  impaired loans / specific allowance: store 23 docs/173 lines | read-covered 9 lines | searches 2 ['interest income recognized impaired loans', 'impaired loans specific allowance'] | ledger 9 ['L001', 'L002', 'L003', 'L005', 'L006', 'L014']
  OREO write-down: store 27 docs/460 lines | read-covered 8 lines | searches 1 ['foreclosed real estate write-downs'] | ledger 5 ['L022', 'L023', 'L024', 'L025', 'L038']
  appraisal / collateral value: store 34 docs/176 lines | read-covered 2 lines | searches 2 ['appraisal', 'appraisals'] | ledger 0 []
  renewal / new credit to keep current: store 35 docs/226 lines | read-covered 55 lines | searches 1 ['restructured'] | ledger 1 ['L047']
== c042 (v6s) cmds/agent {'scheme_A': 68, 'scheme_B': 55, 'scheme_C': 75}
  multi-million announcement: store 3 docs/4 lines | read-covered 2 lines | searches 1 ['multi-million'] | ledger 4 ['L036', 'L043', 'L057', 'L058']
  license/agreement conditions: store 88 docs/230 lines | read-covered 19 lines | searches 0 [] | ledger 7 ['L016', 'L036', 'L038', 'L043', 'L048', 'L050']
  production capacity claim: store 25 docs/71 lines | read-covered 11 lines | searches 0 [] | ledger 6 ['L016', 'L036', 'L038', 'L043', 'L049', 'L057']
== c023 (v6s) cmds/agent {'scheme_C': 74, 'scheme_B': 47, 'scheme_A': 70}
  distributor sales: store 30 docs/570 lines | read-covered 37 lines | searches 0 [] | ledger 8 ['L024', 'L029', 'L036', 'L050', 'L051', 'L052']
  side agreement / return right: store 2 docs/2 lines | read-covered 0 lines | searches 1 ['right of return'] | ledger 1 ['L029']
  warehouse: store 8 docs/9 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
== c029 (v6s) cmds/agent {'scheme_C': 61, 'scheme_B': 51, 'scheme_A': 46, 'scheme_D': 54}
  reinsurance contract: store 41 docs/2358 lines | read-covered 116 lines | searches 0 [] | ledger 8 ['L006', 'L016', 'L031', 'L032', 'L033', 'L034']
  receivable assignment: store 12 docs/72 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
  deferred gain / recoverable: store 17 docs/98 lines | read-covered 18 lines | searches 1 ['losses recoverable'] | ledger 1 ['L057']
== c058 (v6s) cmds/agent {'scheme_C': 43, 'scheme_A': 63, 'scheme_B': 47}
  China subsidiary: store 7 docs/45 lines | read-covered 1 lines | searches 0 [] | ledger 0 []
  commissions: store 30 docs/160 lines | read-covered 13 lines | searches 0 [] | ledger 0 []
  FCPA/improper payments: store 0 docs/0 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
== c056 (v6s) cmds/agent {'scheme_C': 43, 'scheme_A': 27, 'scheme_B': 62}
  mortgage subsidiary trading gains: store 21 docs/309 lines | read-covered 5 lines | searches 0 [] | ledger 0 []
  repurchase agreements: store 6 docs/11 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
  internal control mortgage sub: store 6 docs/27 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
== c059 (v6s) cmds/agent {'scheme_A': 86, 'scheme_C': 73, 'scheme_B': 55}
  work in process: store 21 docs/22 lines | read-covered 2 lines | searches 1 ['Work-in-process'] | ledger 3 ['L027', 'L040', 'L046']
  subsidiary results: store 63 docs/1068 lines | read-covered 53 lines | searches 0 [] | ledger 1 ['L058']
  gross margin: store 36 docs/124 lines | read-covered 10 lines | searches 2 ['gross profit', 'gross profit'] | ledger 2 ['L001', 'L024']
== c016 (v6s) cmds/agent {'scheme_A': 72, 'scheme_C': 40, 'scheme_B': 68, 'scheme_D': 84}
  warranty / land / cost-to-complete accruals: store 23 docs/142 lines | read-covered 9 lines | searches 2 ['warranty', 'warranty'] | ledger 6 ['L052', 'L053', 'L054', 'L056', 'L057', 'L074']
  EPS target / guidance: store 15 docs/30 lines | read-covered 2 lines | searches 1 ['guidance'] | ledger 0 []
  bonus tied to EPS: store 8 docs/102 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
== c001 (v10) cmds/agent {'scheme_A': 71, 'scheme_D': 89, 'scheme_C': 71, 'scheme_B': 84}
  wholesaler / repackager sales: store 13 docs/171 lines | read-covered 69 lines | searches 2 ['wholesaler', 'repackagers'] | ledger 14 ['L012', 'L015', 'L016', 'L017', 'L045', 'L046']
  returns reserve: store 28 docs/283 lines | read-covered 78 lines | searches 3 ['returns reserve', 'reserve for returns', 'returns reserve'] | ledger 13 ['L012', 'L018', 'L046', 'L067', 'L091', 'L095']
  restatement (contamination): store 32 docs/254 lines | read-covered 48 lines | searches 6 ['restatement', 'restated', 'as restated'] | ledger 16 ['L001', 'L002', 'L004', 'L019', 'L020', 'L021']
== c010 (v10) cmds/agent {'scheme_B': 107, 'scheme_A': 33, 'scheme_C': 41, 'scheme_D': 76}
  allowance for loan losses: store 43 docs/901 lines | read-covered 28 lines | searches 4 ['allowance for loan losses', 'allowance for loan losses', 'allowance for loan losses as a percentage of nonperforming loans'] | ledger 3 ['L020', 'L021', 'L047']
  appraisal: store 9 docs/54 lines | read-covered 3 lines | searches 1 ['appraisal'] | ledger 0 []
  impaired loans: store 21 docs/126 lines | read-covered 18 lines | searches 3 ['impaired loans interest income recognized', 'impaired loans no specific allowance', 'impaired loans totaled'] | ledger 7 ['L002', 'L017', 'L018', 'L019', 'L040', 'L042']
== c040 (v10) cmds/agent {'scheme_C': 65, 'scheme_D': 54, 'scheme_B': 56, 'scheme_A': 68}
  Polymer Additives unit: store 28 docs/72 lines | read-covered 5 lines | searches 0 [] | ledger 0 []
  segment results: store 30 docs/728 lines | read-covered 40 lines | searches 2 ['segment operating income', 'segment'] | ledger 5 ['L010', 'L011', 'L012', 'L013', 'L044']
== c007 (v9) cmds/agent {'scheme_D': 75, 'scheme_B': 37, 'scheme_A': 46, 'scheme_C': 57}
  intercompany: store 4 docs/4 lines | read-covered 0 lines | searches 0 [] | ledger 0 []
  expenditures billable to clients: store 17 docs/34 lines | read-covered 5 lines | searches 1 ['billable to clients'] | ledger 2 ['L022', 'L023']
  reconciliation / write-off: store 17 docs/23 lines | read-covered 1 lines | searches 0 [] | ledger 0 []
== c008 (v9) cmds/agent {'scheme_B': 67, 'scheme_A': 51, 'scheme_D': 63, 'scheme_C': 75}
  reinsurance: store 27 docs/479 lines | read-covered 32 lines | searches 3 ['reinsurance', 'reinsurance recoverable', 'reinsurance'] | ledger 9 ['L039', 'L041', 'L042', 'L059', 'L085', 'L086']
  guarantee default: store 16 docs/102 lines | read-covered 6 lines | searches 0 [] | ledger 0 []
  retroactive: store 6 docs/10 lines | read-covered 2 lines | searches 2 ['retroactive', 'retroactive'] | ledger 3 ['L041', 'L086', 'L087']
== c019 (v9) cmds/agent {'scheme_C': 61, 'scheme_B': 55, 'scheme_D': 68, 'scheme_A': 62}
  impairment of leased equipment: store 33 docs/511 lines | read-covered 39 lines | searches 5 ['impairment', 'impairment', 'impairment aircraft'] | ledger 7 ['L006', 'L014', 'L017', 'L018', 'L066', 'L076']
  fair value / market data: store 36 docs/1248 lines | read-covered 12 lines | searches 0 [] | ledger 1 ['L059']
  residual value: store 38 docs/789 lines | read-covered 46 lines | searches 3 ['residual value vessels Wilhelmsen', 'unguaranteed residual', 'unguaranteed residual values'] | ledger 4 ['L057', 'L059', 'L062', 'L063']
== c027 (v9) cmds/agent {'scheme_A': 70, 'scheme_D': 56, 'scheme_B': 76, 'scheme_C': 57}
  Q4 revenue by region: store 49 docs/798 lines | read-covered 10 lines | searches 0 [] | ledger 0 []
  side agreement / terms not final: store 41 docs/1166 lines | read-covered 17 lines | searches 1 ['purchase order'] | ledger 0 []
== c031 (v9) cmds/agent {'scheme_D': 54, 'scheme_A': 62, 'scheme_B': 59, 'scheme_C': 65}
  allowance for doubtful accounts: store 4 docs/4 lines | read-covered 1 lines | searches 1 ['allowance for doubtful'] | ledger 0 []
  past due / unreconciled: store 23 docs/28 lines | read-covered 2 lines | searches 0 [] | ledger 2 ['L017', 'L036']
== c047 (v9) cmds/agent {'scheme_A': 97, 'scheme_D': 80, 'scheme_B': 39, 'scheme_C': 69}
  VSOE: store 26 docs/171 lines | read-covered 9 lines | searches 0 [] | ledger 0 []
  license + services contracts: store 84 docs/3566 lines | read-covered 82 lines | searches 1 ['Services Industries operating income total revenues'] | ledger 2 ['L046', 'L057']
== c050 (v9) cmds/agent {'scheme_B': 59, 'scheme_D': 80, 'scheme_A': 41, 'scheme_C': 61}
  impaired construction loans: store 35 docs/721 lines | read-covered 30 lines | searches 5 ['impaired loans interest income recognized', 'specific allowance impaired loans', 'Table 21 impaired loans without specific allowance'] | ledger 8 ['L001', 'L002', 'L003', 'L010', 'L014', 'L015']
  guarantor recoveries: store 57 docs/190 lines | read-covered 3 lines | searches 0 [] | ledger 0 []
  appraisal vs non-appraiser: store 31 docs/307 lines | read-covered 10 lines | searches 0 [] | ledger 4 ['L017', 'L018', 'L021', 'L072']
== c055 (v9) cmds/agent {'scheme_A': 52, 'scheme_D': 68, 'scheme_B': 41, 'scheme_C': 51}
  land option entities: store 21 docs/157 lines | read-covered 16 lines | searches 1 ['options to purchase land'] | ledger 5 ['L007', 'L009', 'L018', 'L066', 'L087']
  consolidation of land entities: store 30 docs/313 lines | read-covered 50 lines | searches 1 ['consolidated statements of operations'] | ledger 0 []
  expired options written off: store 8 docs/40 lines | read-covered 1 lines | searches 0 [] | ledger 0 []
```
