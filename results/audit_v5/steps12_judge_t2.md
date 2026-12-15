# Step 1+2 加入後的判斷示範：c059 vs n059（run t2，各 1 次，2026-12-15）

程式：experiment/audit_v5/steps12.py（Step 1、2 提示詞與程式檢查），judge_simple.py --s12。

結果：c059 p=0.07（判斷引文 28 過 4 不過），n059 p=0.12（27 過）。方向錯（無 Step 1-2 時兩家都是 0.12）。

# c059: Step 1 and Step 2 (program-checked; run t2)

Quotes: 69 pass, 1 fail. Format problems: none.

## Step 1 risk profile

The company is a U.S. electronic contract manufacturer (EMS) that builds high-reliability, low-to-medium volume, high-mix circuit card assemblies, cable and wire harnesses and precision sheet metal to customer specifications, mostly on a turnkey basis where it buys the components itself. Customers are OEMs in military/aerospace (43% of fiscal 2012 sales, down from 56%), medical, industrial and communications; two customers (GE 19%, Sigma 15%) made up about a third of sales. Product revenue is recognised when goods ship or title and risk pass, with a small (<5%) stream of material-management service revenue recognised in proportion to materials procured. Fiscal 2012 revenue rose 8.8% to $145.0 million and net income to $7.8 million, while receivables rose 19.4% and gross inventory 21.3%, and the revolver borrowing base is tied to receivables and inventory. The main judgements are the excess/obsolete inventory reserve and costing of work in process, the allowance for doubtful accounts, warranty and other accruals, goodwill ($13.8 million, mostly the AC8 acquisition) and the AC8 customer intangible, and deferred tax assets.

| id | account | categories | why | signals | quotes ok |
|---|---|---|---|---|---|
| K1 | Inventories (work in process, raw materials) and the excess/obsolete reserve | R3, U3 | Gross inventory rose 21.3% against cost of sales growth of 8.8%, with raw materials up 26.4% and WIP up 20.4%; WIP jumped 19.4% in Q3 while quarterly cost of sales fell 3.9%, and finished goods swung +51% then -44% in Q2/Q3. In a custom, high-mix turnkey business, valuing WIP (labour and overhead absorbed into partly built assemblies) and judging excess components bought in minimum lots against customer forecasts are judgement-heavy; overstated WIP or a too-small reserve would raise gross margin directly, and inventory also feeds the borrowing base. The reserve rose 40.5%, so the reverse (excess write-downs) should also be considered. | SQ2, SQ4, SQ5, SQ6, SQ8, SQ14, SQ21 | 5/5 |
| K2 | Revenue cut-off and accounts receivable | R2, R1, R4 | Receivables grew 19.4% against revenue growth of 8.8%, and in Q3 receivables rose 8.1% while quarterly revenue fell 5.3%; receivables/quarterly revenue moved from 0.56 to 0.63. Revenue is recognised at shipment to a few large customers under rolling forecasts, backlog fell 22%, and the revolver lends 85% of eligible receivables, which together create pressure and opportunity for shipments pulled forward at quarter ends or for receivables whose collectability is overstated; the allowance rose only to $406 thousand with no write-offs. | SQ1, SQ3, SQ18, SQ34 | 5/5 |
| K3 | Goodwill and AC8 customer-relationship intangible | R5 | Goodwill of $13.8 million (about a third of equity) relates mostly to AC8, and $5.9 million was assigned to AC8 customer relationships on Level 3 assumptions; yet AC8 missed its calendar-2011 sales and backlog targets (producing a $2.2 million contingent-consideration gain) and military/aerospace revenue fell 13%. No impairment was recorded and goodwill may be cleared by a qualitative assessment, so the carrying value rests on management judgement. |  | 5/5 |
| K4 | Accrued liabilities and reserves (warranty, payroll/bonus accruals) | R6, U2 | The warranty provision fell from $412 thousand to $167 thousand and the reserve fell 13.4% while revenue rose 8.8%; accrued payroll fell 13% and Q4 S&A dropped $1.0 million on lower payroll and bonus costs. Reserves that are too small (or released) lift earnings; the Q4 reserve rebound and quarterly swings also allow smoothing between quarters. | SQ27, SQ28, SQ31, SQ35 | 3/3 |
| K5 | Gross profit / cost of sales classification and prior-quarter figures | R7, R6 | Fiscal 2011 quarterly gross profit printed in the 10-K differs from the same quarters in the 10-Qs (Q1 4,583 vs 4,804; Q2 6,944 vs 7,361; Q3 6,156 vs 6,570) without a stated restatement, and the 10-K's 2011 quarters sum to about $24.7 million against $25.8 million annual gross profit. Unexplained shifts between cost of sales and other lines can move reported margins and comparisons; the company describes only reclassifications that do not affect income and AC8 retrospective adjustments recorded currently. | SX1, SX2, SX3 | 5/5 |

## Step 2 hypotheses

| id | risks | account | category | direction | mechanism | footprint | refuted by |
|---|---|---|---|---|---|---|---|
| H1 | K1 | Inventories - work in process and raw materials (and the excess/obsolete reserve) | R3 | overstate_earnings | Labour, overhead or component costs that should have gone to cost of sales are left in (or added to) work in process on custom turnkey builds, and excess components bought against customer forecasts are kept at cost with too small an excess/obsolete reserve, lowering cost of sales and lifting gross margin in Q2-Q3 fiscal 2012. | Inventory note (10-Q for June 29, 2012): WIP jumps from 7,068 to 8,436 (+19.4%) in Q3 while quarterly cost of sales falls 3.9%; inventory/quarterly COGS rises from 0.61 (FY2011Q4) to 0.73 (Q3); Q2-Q3 gross margins 21.7% and 20.6% are the highest of the eight quarters; year-end gross inventory +21.3% vs COGS +8.8% (raw materials +26.4%); the reserve grows only to 1,260; then Q4 WIP and raw materials fall while Q4 gross margin drops to 18.3% (a possible partial unwind). Operating cash flow before working capital 17.7 million vs working-capital use of 4.8 million. | Physical counts and WIP roll-forward at June 29 and September 30, 2012 agree to the ledger; Q3 WIP is matched to specific customer orders that shipped and were billed at normal margins in Q4/Q1 fiscal 2013; overhead absorption rates and standard-cost variances are consistent with fiscal 2011; aged raw-material listing shows the build-up is covered by customer forecasts or non-cancellable reimbursement terms; no large inventory write-down follows in fiscal 2013. |
| H2 | K2 | Net sales and accounts receivable (cut-off and collectability) | R2 | overstate_earnings | Shipments are pulled forward or recognised before title and risk pass at quarter ends (especially June 29 and September 30, 2012) to the few large OEM customers who buy on rolling forecasts, and the allowance for doubtful accounts is kept low (no write-offs in fiscal 2012) so that slow or disputed balances stay at full value; receivables also feed the revolver borrowing base (85% of eligible receivables). | Balance sheets: receivables rise 8.1% in Q3 (20,979 to 22,678) while Q3 revenue falls 5.3%; year-end receivables +19.4% vs revenue +8.8%; AR/quarterly revenue moves from 0.56 to 0.63 in Q3-Q4; year-end backlog 22% lower although sales grew; allowance only 406 (1.7% of receivables) with zero write-offs in fiscal 2012 (Note on receivables, 10-K); customer concentration (GE 19%, Sigma 15%). | Shipping documents and customer acknowledgements for the last weeks of Q3 and Q4 show title passed before period end; cash received after September 30, 2012 clears the year-end receivables in normal terms; aging by customer shows no growth in past-due balances; DSO rise is explained by the new industrial contract's longer payment terms; no credit memos or returns in Q1 fiscal 2013 relating to fiscal-2012 shipments. |
| H3 | K3 | Goodwill (AC8) and AC8 customer-relationship intangible; contingent consideration gain | R5 | overstate_earnings | Management avoids a goodwill or intangible impairment for AC8 by relying on a qualitative assessment or optimistic Level 3 assumptions (customer attrition, discount rate) even though AC8 missed its calendar-2011 sales and backlog target, while at the same time recording the shortfall as a $1.1 million contingent-consideration gain in fiscal 2012 income. | Goodwill unchanged at 13,810 at both year ends; no impairment charge; other (income)/expense of (1,050) in fiscal 2012 driven by the $1.1 million contingent-consideration gain (total $2.2 million); military/aerospace revenue down 13.0%; customer intangible still amortised over 15 years with no change in useful life; goodwill accounting-policy note mentions the qualitative test. | AC8 reporting-unit fair-value test (quantitative) with a substantial cushion and assumptions consistent with AC8's actual post-acquisition sales and the company's forecasts; AC8's customer retention since acquisition matches the attrition rate used; the contingent-consideration measurement follows the acquisition agreement formula and was settled in cash and stock in Q3. |
| H4 | K4 | Warranty reserve and accrued payroll/bonus | R6 | overstate_earnings | The warranty provision is cut (167 vs 412 thousand) and the reserve run down while sales grow, and bonus/payroll accruals at year end are understated, lifting fiscal-2012 and Q4 operating profit. | Warranty note: provision 167 vs 412; reserve 448 to 388 (-13.4%) while revenue +8.8%; reserve falls each quarter Q1-Q3 (414, 372, 315) then rebounds to 388; accrued payroll and related expenses 2,676 vs 3,092 (-13%) despite 84 more employees; Q4 S&A down $1.0 million to 9.7% of revenue 'primarily due to decreased payroll and bonus costs'. | Warranty claims history and claims paid in fiscal 2012-2013 support the lower rate; bonus accrual recomputed from the fiscal-2012 Management Incentive Plan formula matches the recorded amount and the amounts paid after year end; no unrecorded invoices or claims appear in the search for unrecorded liabilities after September 30, 2012. |
| H5 | K1, K2, K4 | Reserves and allowances in Q1 fiscal 2012 (allowance for doubtful accounts, excess/obsolete inventory reserve, accruals) | U2 | understate_earnings | Earnings management by smoothing: in the weak first quarter (operating profit 954, gross margin 16.2%) reserves are built beyond need (allowance +35%, inventory reserve +20%) and later released or not replenished (warranty reserve down Q1-Q3, allowance reduced in Q4) to support Q2-Q4 results; alternatively, excess inventory write-downs (U3) create a cushion for later sales of written-down stock. | Q1 10-Q: allowance rises from 305 to 412 with receivables flat (+0.1%) and no write-offs; inventory reserve 897 to 1,076 (+20% vs inventory +7%); Q1 gross margin 16.2% vs 21.7% in Q2; later allowance 438 to 406 in Q4 and warranty reserve 414 to 315 by Q3; reserve movements per the roll-forward tables in the 10-Qs and 10-K. | Q1 reserve additions tied to specific customers or specific obsolete part numbers that were later written off or scrapped; reversals in later quarters tied to specific collections or usage; Q1 margin dip explained by documented mix or start-up costs; no pattern of reserve releases timed to quarter-end results. |
| H6 | K5 | Cost of sales / gross profit presentation of fiscal-2011 quarters | R7 | overstate_earnings | Fiscal-2011 quarterly gross profit is lowered in the 10-K's quarterly note (by moving costs between cost of sales and S&A, or by undisclosed restatement) so that fiscal-2012 gross-margin improvement looks larger, without a disclosed restatement or reconciliation. | 10-K quarterly data: FY2011 Q1 gross profit 4,583 vs 4,804 in the 10-Q; Q2 6,944 vs 7,361; Q3 6,156 vs 6,570; the 10-K FY2011 quarters sum to about 24.7 million vs annual gross profit 25.8 million, while quarterly net income figures are unchanged; only a generic reclassification note and an AC8 prior-period adjustment note are given. | A reconciliation showing the differences are a reclassification of specific accounts between cost of sales and S&A (net income unchanged), applied consistently to fiscal 2012 quarters and the annual figures, or a typographical error in the quarterly table corrected later. |

## Fraud triangle (counted = answer yes with at least one valid quote)

| item | meaning | agent answer | counted | note |
|---|---|---|---|---|
| P1 | operating losses / falling margins | no | no | No operating losses; full-year gross profit, operating profit and net income all rose. Gross margin was flat for the year (19.3%) but fell in Q4 to 18.3% from 20.1% and Q1 was weak (16.2%). |
| P2 | covenants or receivable/inventory-based borrowing | yes | yes | Covenants are met with headroom (debt/EBITDARS 1.51x vs 3.25x max; FCCR 1.82x vs 1.25x min), but the revolver borrowing base depends on eligible receivables and inventory, and a waiver of the excess-cash-flow prepayment was needed for fiscal 2011 and 2012. |
| P3 | need for new financing | no | no | No equity or debt issue in or right after fiscal 2012; the company repaid $7.5 million of borrowings and states liquidity is sufficient. The revolver runs only to December 17, 2013, so a renewal is due within about 15 months of year end. |
| P4 | just meets a target or prior year | no | no | No earnings guidance or targets are printed. Pre-tax income beat the prior year by about 22% (not narrowly); Q4 net income (2,001) was below the prior Q4 (2,631). Both years include a $1.1 million contingent-consideration gain. |
| P5 | pay tied to earnings | yes | yes | Executives have a fiscal-2012 Management Incentive Plan (cash awards on fiscal-year performance; the 2013 plan is described as such) and hold options, restricted stock and RSUs; the plan terms and fiscal-2012 targets are not in these documents. |
| O1 | related-party transactions | yes | yes | The CFO (interim from January 2012, CFO from May 2012) is a partner and shareholder of the CPA firm Insero, which the company pays for his services under an engagement letter; the amount is not printed in these documents. No other related-party transactions were found. |
| O2 | hard-to-verify estimates | yes | yes | Goodwill 13.8 million and the AC8 customer intangible on Level 3 inputs, deferred tax assets resting on NOL carryforwards, the excess/obsolete inventory reserve and WIP costing, the allowance and warranty reserves are all judgemental. |
| O3 | control weakness | no | no | Management concluded ICFR was effective with no changes; there is no auditor attestation (smaller reporting company), and the CFO function changed hands during the year (outsourced interim CFO from January 2012). |
| O4 | auditor change | no | no | The same firm signed the fiscal 2011 and 2012 audit reports; Item 9 reports no changes in or disagreements with accountants. |
| O5 | board dominated by management | yes | yes | The CEO is also Chairman of the Board (since 2001). The other six signing directors appear to be non-management and 'independent members' approve CEO pay, so the board is not otherwise management-dominated. |

## c059 judge_s12_1
```json
{
 "probability": 0.07,
 "summary": "The largest fiscal-2012 signals are a build-up of inventory (+21.3% vs cost of sales +8.8%, WIP +19.4% in Q3) and receivables (+19.4% vs revenue +8.8%, +8.1% in Q3 while Q3 revenue fell 5.3%); the company explains them only in general terms (higher receivables and inventories funded partly by payables), but the surrounding figures (accounts payable up $2.9 million, reserves and allowance growing faster than the balances, receivable concentration falling from 28% to 10%, a Q4 partial unwind of inventory with a lower Q4 margin) point toward real working-capital growth rather than inflated assets. The S-X gross-profit differences are a disclosed reclassification between cost of sales and S&A that leaves net income unchanged (the 10-K quarterly note simply carried the old Q1-Q3 2011 figures), so overall the risk of intentional material misstatement looks low, with inventory/WIP valuation as the main residual area to test.",
 "issues": [
  {
   "rank": 1,
   "account": "Inventories (work in process, raw materials) and excess/obsolete reserve",
   "signal_ids": [
    "SQ2",
    "SQ4",
    "SQ5",
    "SQ6",
    "SQ15",
    "SQ8",
    "SQ14"
   ],
   "hypothesis_ids": [
    "H1"
   ],
   "concern": "Gross inventory grew 21.3% vs cost of sales 8.8% and WIP jumped 19.4% in Q3 while Q3 cost of sales fell; if costs were left in WIP or excess components under-reserved, inventory and gross profit (Q2-Q3 margins 21.7%/20.6%) would be overstated.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Management attributes the cash used to 'higher receivables and inventories' and the margin to product mix and 'improvements in purchasing and inventory management'; no specific reason (customer program, forecast build) for the inventory build is given. Partly corroborated by other figures: accounts payable rose $2.9 million (purchases financed by suppliers), the excess/obsolete reserve rose 40.5% (faster than inventory), and WIP/raw materials fell in Q4 with Q4 gross margin dropping to 18.3%."
   },
   "evidence": [
    {
     "doc_id": "10q_2012-08-09_2012-06-29",
     "line": 836,
     "quote": " Work-in-process | 8,436 | 6,821 | ",
     "check": "pass"
    },
    {
     "doc_id": "10q_2012-08-09_2012-06-29",
     "line": 1585,
     "quote": "the nine month period ended June 29, 2012, mainly due to higher receivables and inventories, partially offset by an increase in",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1245,
     "quote": "prior fiscal year as well as changes in product mix and improvements in purchasing and inventory management.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2207,
     "quote": " Reserve for excess/obsolete inventory | (1,260 | ) | (897 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1514,
     "quote": " Accounts payable | 15,697 | 12,750 | ",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 2,
   "account": "Net sales cut-off and accounts receivable",
   "signal_ids": [
    "SQ1",
    "SQ3",
    "SQ18"
   ],
   "hypothesis_ids": [
    "H2"
   ],
   "concern": "Receivables rose 8.1% in Q3 while Q3 revenue fell 5.3% and ended the year +19.4% vs revenue +8.8% (AR/quarterly revenue 0.56 to 0.63), with backlog down 22%; quarter-end shipments pulled forward would overstate revenue and receivables.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Only the generic 'higher receivables' wording; no DSO or payment-terms explanation. Partial counter-evidence in other figures: receivables from customers above 10% fell from 28% to 10% of the balance (no single-customer build-up), the allowance rose 33% (to 1.75% of receivables), annual operating cash flow (12,970) still exceeded net income (7,760), and Q4 AR grew in line with Q4 revenue."
   },
   "evidence": [
    {
     "doc_id": "10q_2012-08-09_2012-06-29",
     "line": 129,
     "quote": "Accounts receivable, net of allowance | 22,678 | 19,423 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 423,
     "quote": "outstanding balances at September 30, 2012 (one customer), and 28% of outstanding balances at September 30, 2011(two customers).",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 425,
     "quote": " Our backlog at the end of fiscal 2012 was 22% lower than at",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1665,
     "quote": " Accounts receivable | (3,871 | ) | (1,656 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1671,
     "quote": " Net cash flows from operating activities | 12,970 | 12,806 | ",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 3,
   "account": "Warranty reserve and accrued payroll/bonus",
   "signal_ids": [
    "SQ27",
    "SQ28",
    "SQ31",
    "SQ35"
   ],
   "hypothesis_ids": [
    "H4",
    "H5"
   ],
   "concern": "Warranty provision fell to 167 from 412 and accrued payroll fell 13% while S&A dropped $1.0 million in Q4 on lower bonus costs; under-accrual would overstate earnings, but amounts are small (under 3% of net income for warranty).",
   "innocent_explanation": {
    "found": true,
    "type": "verifiable",
    "text": "The warranty roll-forward shows actual warranty costs fell from 376 to 227, so the lower provision tracks lower claims and the year-end reserve (388) covers 1.7 years of claims vs 1.2 years a year earlier. The bonus reduction is management's word only."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2516,
     "quote": " Provision/(reversal) | 167 | 412 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2517,
     "quote": " Warranty costs | (227 | ) | (376 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1182,
     "quote": "of the prior year. The decrease is primarily due to decreased payroll and bonus costs.",
     "check": "pass"
    }
   ]
  }
 ],
 "signals_dismissed": [
  {
   "signal_ids": [
    "SX1",
    "SX2",
    "SX3"
   ],
   "why": "Verifiable reclassification: the 10-K FY2011 printed annual gross profit 24,257 and quarterly 4,583/6,944/6,156/6,574; the fiscal-2012 filings restate fiscal-2011 gross profit to 25,757 (about $1.5 million moved from cost of sales to S&A, net income unchanged at 1,049/1,747/1,333/2,631 in both). The FY2012 10-K quarterly note updated Q4 2011 (7,024) but left the old Q1-Q3 2011 figures, a presentation error in an unaudited table for the prior year that does not affect fiscal-2012 income."
  },
  {
   "signal_ids": [
    "SB1",
    "SB2",
    "SB3",
    "SB4",
    "SB5",
    "SB6",
    "SB7",
    "SB8",
    "SB9",
    "SB10",
    "SB11",
    "SB12",
    "SB13"
   ],
   "why": "Headcount (+10.0%) and manufacturing staff (+8.8%) grew in line with revenue (+8.8%); unchanged facilities are normal for an 8.8% volume increase. The 'employees added' measure is a flow, not a capacity measure."
  },
  {
   "signal_ids": [
    "SQ7",
    "SQ16",
    "SQ17",
    "SQ25",
    "SQ22"
   ],
   "why": "Q4 and year-on-year finished goods/raw materials/WIP decreases relative to cost of sales are the reverse of overstatement (partial unwind of the Q2-Q3 build) and are considered within issue 1."
  },
  {
   "signal_ids": [
    "SQ13",
    "SQ23",
    "SQ9",
    "SQ10",
    "SQ11",
    "SQ12",
    "SQ19",
    "SQ20",
    "SQ36",
    "SQ40"
   ],
   "why": "Smaller quarterly gaps that are either in the conservative direction or part of the same inventory/receivable build analysed in issues 1-2."
  },
  {
   "signal_ids": [
    "SQ21",
    "SQ24",
    "SQ26",
    "SQ29",
    "SQ30",
    "SQ32",
    "SQ33",
    "SQ34",
    "SQ37",
    "SQ39",
    "SQ38"
   ],
   "why": "Reserve and allowance gaps are each under 2.5% of net income; the inventory reserve and allowance grew faster than their bases over the year (conservative), and the Q1 build/Q4 release pattern is too small to matter (see H5)."
  }
 ],
 "hypotheses": [
  {
   "id": "H1",
   "conclusion": "uncertain",
   "why": "The footprint exists (inventory +21.3% vs COGS +8.8%, Q3 WIP +19.4% while COGS fell, highest margins in Q2-Q3) and the company gives no specific reason for the build-up. But several figures cut against deliberate overstatement: accounts payable rose $2.9 million (real purchases), the excess/obsolete reserve grew 40.5% (faster than inventory), WIP and raw materials fell in Q4, and Q2-Q3 margins are explained by mix with Q3 2012 margin (20.6%) close to Q4 2011 (20.1%). Testing WIP roll-forward and counts would be needed to refute it fully.",
   "evidence": [
    {
     "doc_id": "10q_2012-08-09_2012-06-29",
     "line": 836,
     "quote": " Work-in-process | 8,436 | 6,821 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1514,
     "quote": " Accounts payable | 15,697 | 12,750 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2207,
     "quote": " Reserve for excess/obsolete inventory | (1,260 | ) | (897 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10q_2012-08-09_2012-06-29",
     "line": 1475,
     "quote": "product mix, which caused a decrease in material costs.",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H2",
   "conclusion": "uncertain",
   "why": "Q3 receivables rose while revenue fell and year-end DSO lengthened, with only a generic explanation. Against it: receivable concentration fell from 28% to 10% (no large-customer pull-forward at year end), Q4 receivables grew in line with Q4 revenue, the allowance rose faster than receivables, and operating cash flow remained well above net income. Lower backlog with higher sales is attributed to military funding delays and an aerospace customer insourcing, which are external facts but not checkable here.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 423,
     "quote": "outstanding balances at September 30, 2012 (one customer), and 28% of outstanding balances at September 30, 2011(two customers).",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1671,
     "quote": " Net cash flows from operating activities | 12,970 | 12,806 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2190,
     "quote": " $ | 406 | ",
     "check": "fail"
    }
   ]
  },
  {
   "id": "H3",
   "conclusion": "uncertain",
   "why": "Goodwill is unchanged at 13,810 with no impairment while AC8 missed its targets, and the $1.1 million contingent-consideration gain is in fiscal-2012 income. The gain itself is verifiable: it follows the acquisition-agreement formula and was settled in cash and shares through escrow. The impairment judgement cannot be tested from these documents; no evidence of a missed impairment was found, and consolidated results improved.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1503,
     "quote": "Goodwill | 13,810 | 13,810 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1986,
     "quote": "previously reported on Form 8-K, the Company received payment in the form of cash and 68,625 shares of Company common stock during",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1792,
     "quote": "No impairment charges were recorded by TICKA during fiscal 2012 or 2011.",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H4",
   "conclusion": "refuted",
   "why": "For warranty, the roll-forward shows claims fell from 376 to 227, so a lower provision is consistent with experience and the reserve's coverage of annual claims rose. The accrued payroll decline is small (416 thousand, about 5% of net income) and explained by lower bonus costs; not material even if partly understated.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2517,
     "quote": " Warranty costs | (227 | ) | (376 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2520,
     "quote": " $ | 388 | ",
     "check": "fail"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1515,
     "quote": " Accrued payroll and related expenses | 2,676 | 3,092 | ",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H5",
   "conclusion": "refuted",
   "why": "The amounts are too small to smooth results: the Q1 allowance build was 107 and the Q4 release 32; the inventory reserve rose in every quarter except a 35 change in Q2 and was never released; full-year allowance provision 101 with no write-offs. Reserve movements are about 1-2% of net income.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2186,
     "quote": " Provision for doubtful accounts/(reversal) | 101 | 70 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2207,
     "quote": " Reserve for excess/obsolete inventory | (1,260 | ) | (897 | ) | ",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H6",
   "conclusion": "refuted",
   "why": "The differences come from a reclassification between cost of sales and S&A (fiscal-2011 annual gross profit 24,257 in the FY2011 10-K vs 25,757 in the FY2012 10-K, net income 6,760 in both); the FY2012 10-K quarterly note left the pre-reclassification Q1-Q3 2011 figures from the FY2011 10-K. This is a disclosure inconsistency in an unaudited prior-year table, it does not affect income, and the reclassification raises the 2011 comparative gross margin, which makes 2012 improvement look smaller, not larger.",
   "evidence": [
    {
     "doc_id": "10K_FY2011",
     "line": 3462,
     "quote": " 4,583 | ",
     "check": "fail"
    },
    {
     "doc_id": "10K_FY2011",
     "line": 1024,
     "quote": " 6,574 | ",
     "check": "fail"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1219,
     "quote": " Gross profit | 27,956 | 25,757 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1740,
     "quote": "financial statement line-item to another, without affecting income before or after taxes.",
     "check": "pass"
    }
   ]
  }
 ]
}```

# n059: Step 1 and Step 2 (program-checked; run t2)

Quotes: 62 pass, 1 fail. Format problems: none.

## Step 1 risk profile

Company A is a development-stage company that is developing zero-emission electric generating systems (a pressure-driven motor driven by an organic Rankine / organic pressure-driven cycle that runs on waste heat). It has no commercial product: its single European licensee, Newton, has not sold any system because of technical problems. In 2012 its only revenue ($193,692) was licensing fees on the former Biotech IP, which comes from a licensee (VDF FutureCeuticals). There was no product revenue and no cost of goods sold, and every quarter-end receivable equals that quarter's revenue. Licensing and royalty revenue is recognised 'in accordance with the terms of the specific agreement'. Product sales would be deferred until the agreement is 100% complete. The main judgements are in the Cornerstone acquisition: management valued it at $3,297,200 (intellectual property $659,440 and goodwill $2,637,760), then fully impaired the goodwill at December 31, 2012 and left the IP at $494,580. Others are the collectibility of the licensing receivable, Black-Scholes values for warrants, derivative liabilities and stock compensation, the deferred tax valuation allowance and going concern, all with an ineffective control environment.

| id | account | categories | why | signals | quotes ok |
|---|---|---|---|---|---|
| K1 | Licensing revenue and accounts receivable (Q4 2012 cut-off, existence) | R2, R1, R4 | Revenue is the company's only inflow, and it backs both investor communications and the collateral for the new secured notes. Q4 2012 revenue of $115,686 is 60% of the year and is entirely still in receivables at year end. AR grew 512% while annual revenue grew 0.2%. MD&A says the full $193,692 was 'received' in 2012, which does not fit the higher year-end receivable. No allowance was provided. The 'terms of the specific agreement' policy leaves management to decide when fees are earned, and there are no licensee reports in the filing to support the amounts, so cut-off and existence of the Q4 fees are at risk. | SQ1, SQ2, SQ4 | 5/5 |
| K2 | Goodwill impairment (Cornerstone), Q4 2012 | U3, U4 | The entire $2,637,760 of goodwill was written off at December 31, 2012. The trigger was an event in March 2013, the managing member's resignation, so the charge's timing and size are management's call. It drives most of the $3.05m Q4 loss and the year's net loss. A large Q4 write-down in a year with no operations to protect may be a big bath. Whether the March 2013 event belongs in 2012 (recognised or non-recognised subsequent event) is also a judgement. |  | 4/4 |
| K3 | Intellectual property intangible from Cornerstone and the acquisition-date valuation | R5 | The IP ($494,580 net) is 69% of total assets and keeps the company's equity positive ($178,801). The same resignation that wiped out goodwill did not lead to any IP impairment. The purchase price ($3.3m, paid in shares at $1.37 when the stock later traded at about $0.20-$0.30) and the split between IP and goodwill were management estimates in a related-party deal: the seller became COO and director, and his company owns the facility. IP valuation and recoverability are therefore at risk. |  | 4/4 |
| K4 | Related-party transactions, going concern and disclosure | R7 | Many related parties are involved: share buybacks from both founders, including 3,000,000 shares for $530,000 from the departing president, part settled with a related-party payable; secured notes sold to existing stockholders and booked as related-party notes; rent paid to a director; and Newton affiliates both investing and receiving settlement warrants. Cash was $45,283 at year end, there was not enough cash to keep operating, and controls were ineffective. Complete disclosure of these relationships, and an adequate going-concern disclosure, are at risk. | SB1 | 5/5 |
| K5 | Warrants, derivative liability and stock-based compensation (and related expense) | R6, U2 | Equity instruments are issued constantly: placement warrants, settlement warrants, note warrants, consultant options and acquisition warrants. Their values come from Black-Scholes inputs that management chooses, including a share value it set itself ($0.41). The split between equity and derivative liability, and the debt discount, are also judgements. These inputs drive stock compensation expense ($658,381), interest expense and the derivative liability, so liabilities and expenses could be over- or understated. |  | 4/4 |
| K6 | Accounts payable and accrued expenses (completeness) | R6 | Accounts payable and accrued expenses swing widely from quarter to quarter (325,980; 68,838; 356,155; 109,568) and fell to $109,568 at year end, when cash was almost gone. Accounting review and supervision controls are reported as ineffective. Year-end accruals (R&D consultants, professional fees, interest on the new notes) could therefore be unrecorded. |  | 3/3 |

## Step 2 hypotheses

| id | risks | account | category | direction | mechanism | footprint | refuted by |
|---|---|---|---|---|---|---|---|
| H1 | K1 | Biotech IP licensing revenue and accounts receivable (Q4 2012) | R2 | overstate_earnings | Licensing fees earned in 2013 (or not yet earned under the agreement terms) are pulled into Q4 2012, or partly fictitious fees are booked, so that 2012 revenue ($193,692) edges past 2011 ($193,391) and the receivable pledged as note collateral looks larger. | Q4 2012 revenue of $115,686 (60% of the year, +243.8% over Q3) with the whole amount sitting in year-end AR of $115,687 (+511.8% vs revenue growth of +0.2%); no allowance in the AR policy note; MD&A says all $193,692 was received in 2012, which conflicts with the balance sheet; revenue recognition note relies only on the terms of the specific agreement. | Licensee (VDF) royalty statements showing Q4 2012 sales underlying the $115,686, and cash receipt of that amount in Q1 2013 in line with prior quarters; the license agreement schedule showing the fee was earned in Q4 2012. |
| H2 | K1 | Accounts receivable (licensing) - valuation and existence | R4 | overstate_earnings | Receivable kept at full value with no allowance although it is uncollected or disputed, avoiding a bad-debt charge and supporting the collateral promised to secured noteholders. | AR 115,687 at 12/31/2012 vs 18,909 a year earlier; AR equals the quarter revenue at every quarter end (AR/quarterly revenue = 1.00); note states no allowance was provided; later 10-Q would show slow or partial collection. | Subsequent receipt of the full $115,687 early in 2013 (MD&A mentions Q1 2013 licensing fees received), and licensee confirmation of the balance. |
| H3 | K2 | Goodwill (Cornerstone acquisition) impairment, Q4 2012 | U3 | understate_earnings | Big bath: the whole $2,637,760 goodwill is written off in 2012 based on a March 2013 resignation, loading a large non-cash loss into a year that is already a loss and clearing the balance sheet so that later years look better; the timing (2012 vs 2013) is a management choice. | Goodwill impairment line of $2,637,760 in the 2012 statement of operations, driving the Q4 loss from operations of about $3.05m; goodwill carrying value zero at 12/31/2012; Q1-Q3 2012 10-Qs show no impairment indicators; the impairment note dates the trigger to the first quarter of 2013. | Evidence that the impairment indicator existed at 12/31/2012 (e.g. resignation agreed or known before year end, Cornerstone business failing in 2012) and a documented two-step ASC 350 test with fair value supporting zero implied goodwill. |
| H4 | K3 | Intellectual property intangible from Cornerstone ($494,580 net) | R5 | overstate_earnings | The IP is kept on the books (no impairment) after the same event that wiped out goodwill, and the acquisition-date allocation ($659,440 IP) was set by management in a related-party deal priced at $1.37 per share; keeping the IP keeps equity positive. | IP net $494,580 after $164,860 amortisation = 69% of total assets; stockholders equity $178,801; no IP impairment in the intangibles note; purchase price allocation note says values were management estimates. | An undiscounted cash flow recoverability test for the IP with supportable projections, an independent valuation of the IP, or evidence the IP does not depend on the departed managing member. |
| H5 | K5, K6 | Accounts payable and accrued expenses; derivative liability and warrant-related interest expense | R6 | overstate_earnings | Year-end consultant, professional-fee and note-interest accruals left unrecorded, and Black-Scholes inputs (management-set $0.41 share value, volatility, term) chosen to keep the derivative liability, debt discount amortisation and stock compensation low. | AP and accrued expenses fall to $109,568 at 12/31/2012 after $356,155 at Q3; interest expense only $14,200 for 2012 despite $325,000 of 10% notes and a $143,000 discount; derivative liability $68,250; stock compensation $658,381; MD&A says cash was spent and Q1 2013 payments made. | Search for unrecorded liabilities (Q1 2013 disbursements and invoices dated 2012), vendor statements, and recomputation of Black-Scholes values with market inputs giving similar amounts. |
| H6 | K4, K5 | Related-party transactions, going concern, and stock compensation disclosure | R7 | overstate_earnings | Incomplete disclosure of related-party dealings (share buyback of 3,000,000 shares for $530,000 from the departing president, secured notes to existing stockholders, rent to a director, fees to the CFO firm, Newton affiliates) and a soft going-concern note that hides how close the company is to stopping operations. | Related-party payable $170,764 on the balance sheet; going concern note (Note 2) describing uncertainty; Item 13 lists buybacks and JLHPA fees; differences between Item 13, the notes and the 10-Q related-party sections would show omissions. | Reconciliation showing every related-party transaction in Item 13 and the MD&A also appears in the financial statement notes with amounts, and a going-concern note that states the cash position and funding needs completely. |

## Fraud triangle (counted = answer yes with at least one valid quote)

| item | meaning | agent answer | counted | note |
|---|---|---|---|---|
| P1 | operating losses / falling margins | yes | yes | Recurring operating losses; 2012 loss from operations $4.74m and going-concern doubt. |
| P2 | covenants or receivable/inventory-based borrowing | yes | yes | No covenants found, but the Q4 2012 secured notes depend on licensing receivables as collateral. |
| P3 | need for new financing | yes | yes | Company raised private placements and secured notes in 2012 and must raise substantial capital promptly. |
| P4 | just meets a target or prior year | yes | yes | 2012 revenue $193,692 just exceeds 2011 revenue $193,391 (+0.2%), helped by a Q4 that is 60% of the year; MD&A also guides 2013 revenue above 2012. |
| P5 | pay tied to earnings | yes | yes | Pay is not tied to earnings, but officers receive options and warrants (stock-price linked), some vesting on operational targets. |
| O1 | related-party transactions | yes | yes | Buyback from founder/former president, notes sold to existing stockholders, rent to director, CFO firm fees, Cornerstone acquisition from officer. |
| O2 | hard-to-verify estimates | yes | yes | Purchase price allocation, goodwill impairment, IP recoverability, Black-Scholes values with management-set share value. |
| O3 | control weakness | yes | yes | Management reports material weaknesses and ineffective ICFR at 12/31/2012; no auditor attestation. |
| O4 | auditor change | no | no | Same firm audited 2012 and 2011; Item 9 reports none. (The firm change in January 2011 followed the predecessor dissolving, with the same partner, outside fiscal 2012.) |
| O5 | board dominated by management | yes | yes | No independent directors; board consists of officers. |

## n059 judge_s12_1
```json
{
 "probability": 0.12,
 "summary": "The one notable signal is the Q4 2012 jump in Biotech IP licensing revenue ($115,686, 60% of the year) that sits uncollected in year-end receivables; the cash-flow statement agrees with the AR increase, but the 10-K gives no reason for the Q4 jump, no licensee report, and the MD&A wrongly says all $193,692 was 'received' in 2012. The other judgement areas (goodwill written off in full, Cornerstone IP kept on the books, Black-Scholes inputs, Q4 interest) are estimate risks in a tiny development-stage company with weak controls; the amounts are small next to the $4.76m loss, and nothing in the filings shows deliberate misstatement, so the fraud probability stays low but above the base rate.",
 "issues": [
  {
   "rank": 1,
   "account": "Licensing revenue and accounts receivable (Q4 2012)",
   "signal_ids": [
    "SQ1",
    "SQ2"
   ],
   "hypothesis_ids": [
    "H1",
    "H2"
   ],
   "concern": "Q4 2012 licensing revenue of $115,686 (vs $14k-$34k in Q1-Q3) may be overstated by fees pulled forward from 2013 or not yet earned, which would also overstate year-end AR of $115,687 (no allowance). The direction is overstated revenue and assets, and the overstatement may be up to about $80-100k.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Licensing fees are recognised under the terms of the agreement and are collected the quarter after they are earned (AR equals the quarter's revenue at every quarter end, and the cash-flow AR change is consistent). MD&A notes fees received in Q1 2013 and expects 2013 fees above 2012, but gives no reason for the Q4 jump and does not say how much of the $115,687 was collected. MD&A also says all $193,692 was 'received' in 2012, which contradicts the balance sheet."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1525,
     "quote": "receivable | 115,687 | 18,909 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 902,
     "quote": "During 2012, we received $193,692 in",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1823,
     "quote": "receivable and prepaid expenses | (119,152 | ) | (37,826 | ) | (162,328 | ) |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1981,
     "quote": "when considered necessary. At December 31, 2012 and 2011, accounts receivable were considered to be fully collectible. Accordingly,",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 791,
     "quote": "from royalty agreements is recognized in accordance with the terms of the specific agreement.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 741,
     "quote": "to the Company for cancellation. The Notes are collateralized by our Biotech license fee revenues. Upon payment in full of the",
     "check": "pass"
    },
    {
     "doc_id": "10q_2012-11-19_2012-09-30",
     "line": 855,
     "quote": "in the first nine months of 2012. In the first nine months of 2012, our revenues of $78,006 came solely from Biotech IP licensing",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 2,
   "account": "Intellectual property from Cornerstone ($494,580) and goodwill impairment",
   "signal_ids": [],
   "hypothesis_ids": [
    "H4",
    "H3"
   ],
   "concern": "The IP may be overstated (no impairment test is disclosed after the inventor's resignation, and it keeps equity positive). Alternatively, the $2,637,760 goodwill charge may have been timed into 2012 as a big bath. Both rest on management estimates made in a related-party acquisition.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Management writes off goodwill 'as a result of Johnson's resignation' in March 2013 and says the acquired values were its own fair-value estimates. The IP is a pending patent application, and no recoverability test is shown. A full goodwill write-off at year end is consistent with going-concern doubt and the stock price falling well below the $1.37 issue price, so the charge is plausible as conservative accounting rather than fraud."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 248,
     "quote": "his officer and director positions in March 2013. As a result of Johnson\u2019s resignation, Management decided to impair the",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 249,
     "quote": "goodwill entirely as of December 31, 2012.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1537,
     "quote": "Property, net of accumulated amortization of $164,860 | 494,580 | \u2014 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2195,
     "quote": "acquired were recorded based on estimates of their fair values determined by management, based on information then available and",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 285,
     "quote": "in connection with the acquisition. There can be no assurance that this patent will be issued or maintained.",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 3,
   "account": "Accounts payable and accrued expenses; note interest; warrant/derivative valuation",
   "signal_ids": [],
   "hypothesis_ids": [
    "H5"
   ],
   "concern": "Year-end accruals may be understated (AP and accrued expenses fell from $356,155 at Q3 to $109,568), and Q4 interest on the $325,000 10% notes looks small. Warrant values rest on a share value of $0.41 set by management. The direction is understated liabilities and expenses, but the amounts are small next to the loss.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "The fall in AP coincides with a new $170,764 related-party payable and with cash from private placements. Total interest of $14,200 is mostly discount amortization of $13,521, which fits notes issued late in Q4. Management determined the fair value of the stock itself."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1548,
     "quote": "$ | 109,568 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1551,
     "quote": "to related parties | 170,764 | \u2014 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1618,
     "quote": "Interest expense | (14,200 | ) | (10,230 | ) | (357,907 | ) | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2453,
     "quote": "pricing model. The Company determined the fair value of its common stock to be $0.41 per share at each of the dates the warrants",
     "check": "pass"
    }
   ]
  }
 ],
 "signals_dismissed": [
  {
   "signal_ids": [
    "SQ3",
    "SQ4",
    "SQ5"
   ],
   "why": "AR moved exactly with that quarter's revenue (difference 0), which fits a licence paid one quarter in arrears."
  },
  {
   "signal_ids": [
    "SB1",
    "SB2"
   ],
   "why": "Revenue is passive licensing fees on the former Biotech IP and does not depend on staff or floor space. Total revenue growth of +0.2% hides a change in mix: licensing rose from $56,170 to $193,692 while 2011 product sales did not recur, so the near-match with 2011 is coincidental."
  }
 ],
 "hypotheses": [
  {
   "id": "H1",
   "conclusion": "uncertain",
   "why": "The footprint is present: Q4 revenue is 60% of the year and all of it is in year-end AR. The cash-flow AR change is consistent with the balance sheet, Q1-Q3 show the same pattern of AR equalling the quarter's revenue, and licensing grew all year (Q1 14,435 to Q3 33,649). There is no licensee report or reason for the Q4 jump, and the MD&A's 'received $193,692' is inaccurate, so cut-off cannot be confirmed from the filings. The amount is small in absolute terms.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 902,
     "quote": "During 2012, we received $193,692 in",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1823,
     "quote": "receivable and prepaid expenses | (119,152 | ) | (37,826 | ) | (162,328 | ) |",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H2",
   "conclusion": "uncertain",
   "why": "No allowance is provided, and the receivable was pledged as note collateral. MD&A mentions licensing fees received in Q1 2013 but not how much, so the receivable is only partly corroborated.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 907,
     "quote": "of the funds raised during the year 2012, as well as most of the $75,000 in gross private placement proceeds and Biotech IP licensing",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2440,
     "quote": "to the License Agreement from VDF FutureCeuticals Inc. (the \u201cLicensee\u201d), as collateral.",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H3",
   "conclusion": "refuted",
   "why": "A big bath would understate 2012 earnings, but a full write-off is consistent with conditions that existed at year end: going-concern doubt, no Cornerstone revenue, and shares issued at $1.37 now trading far lower. Taking the charge in 2012 is the conservative choice and is disclosed openly in MD&A. Timing is a judgement, but there is no sign it was used to manage earnings.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 895,
     "quote": "2012 was impacted significantly by the recognition of a one-time expense of $2,637,760 for the impairment of the goodwill recorded",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H4",
   "conclusion": "uncertain",
   "why": "The IP ($494,580) is a pending patent application from the departed inventor. No recoverability test is disclosed even though the same event triggered the goodwill write-off. Values were management estimates. This is an estimate risk, not evidence of intent.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2195,
     "quote": "acquired were recorded based on estimates of their fair values determined by management, based on information then available and",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 284,
     "quote": "Closed Fluid Loop Evaporation Tower.\u201d This application was filed by Bryce Johnson as inventor and assigned to Cornerstone",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H5",
   "conclusion": "uncertain",
   "why": "AP fell, but a related-party payable rose by $159,611 in operating cash flow, and interest mostly reflects discount amortization on notes issued late in the year. Any unrecorded accruals look small. The $0.41 share value is management-set but immaterial (derivative liability $71,500 initially).",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1827,
     "quote": "to related parties | 159,611 | \u2014 | 159,611 | ",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2449,
     "quote": "of $143,000, of which $71,500 was recorded as additional paid in capital and $71,500 was recorded as a derivative liability. The",
     "check": "pass"
    }
   ]
  },
  {
   "id": "H6",
   "conclusion": "refuted",
   "why": "Related-party items (the facility owned by Johnson, the related-party notes, the payable) are disclosed in the notes, and the going-concern language is explicit about the lack of cash and the possibility of ceasing operations. No omission was found.",
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2626,
     "quote": "costs for use of the facility on a month-to-month basis. Mr. Johnson resigned as an officer and director of the Company in March",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 914,
     "quote": "funds, we may be forced to cease operations.",
     "check": "pass"
    }
   ]
  }
 ]
}```

