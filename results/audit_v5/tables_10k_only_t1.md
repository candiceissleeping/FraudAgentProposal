# 只用受測年度 10-K 建的兩張表（c059、n059，run t1，2026-12-15）

程式：experiment/audit_v5/tables.py。代理人只抄數字和引文，程式驗證引文並計算。

# c059: tables from 10K_FY2012 only (run t1)

## Quarterly table (units: thousands)

Quarterly note found: True (line 2785). * = computed by the program (Q4 = full year - Q1..Q3 for flows; Q4 end = year end for balances). — = not printed in this 10-K.

| item | FY2011Q1 | FY2011Q2 | FY2011Q3 | FY2011Q4 | FY2012Q1 | FY2012Q2 | FY2012Q3 | FY2012Q4 | FY2011 | FY2012 |
|---|---|---|---|---|---|---|---|---|---|---|
| revenue (Net Sales (Third 2012)) | 28,644 | 35,085 | 34,626 | 34,941 | 33,859 | 38,020 | 36,022 | 37,062 | 133,296 | 144,963 |
| cogs (Cost of sales) | — | — | — | 27,917 | — | — | — | 30,263 | 107,539 | 117,007 |
| gross_profit (Gross Profit (Third 2012)) | 4,583 | 6,944 | 6,156 | 7,024 | 5,487 | 8,256 | 7,415 | 6,799 | 25,757 | 27,956 |
| operating_income (Operating profit) | — | — | — | 2,480 | — | — | — | 3,220 | 10,389 | 12,191 |
| net_income (Net Income (Third 2012)) | 1,049 | 1,747 | 1,333 | 2,631 | 948 | 2,607 | 2,203 | 2,001 | 6,760 | 7,760 |
| operating_cash_flow (Net cash flows from operating activities) | — | — | — | — | — | — | — | — | 12,806 | 12,970 |
| accounts_receivable (Accounts receivable, net of allowance) | — | — | — | 19,423* | — | — | — | 23,193* | 19,423 | 23,193 |
| allowance_doubtful_accounts (Allowance, end of period) | — | — | — | 305* | — | — | — | 406* | 305 | 406 |
| inventory_total (Total inventories) | — | — | — | 16,990* | — | — | — | 20,608* | 16,990 | 20,608 |
| inventory_raw_materials (Raw materials) | — | — | — | 8,492* | — | — | — | 10,732* | 8,492 | 10,732 |
| inventory_wip (Work-in-process) | — | — | — | 6,821* | — | — | — | 8,215* | 6,821 | 8,215 |
| inventory_finished_goods (Finished goods) | — | — | — | 1,677* | — | — | — | 1,661* | 1,677 | 1,661 |
| inventory_reserve (Reserve for excess/obsolete inventory) | — | — | — | -897* | — | — | — | -1,260* | -897 | -1,260 |
| warranty_reserve (Reserve, end of period) | — | — | — | 448* | — | — | — | 388* | 448 | 388 |
| accrued_liabilities_2 (Accrued payroll and related expenses) | — | — | — | 3,092* | — | — | — | 2,676* | 3,092 | 2,676 |
| accrued_liabilities_3 (Other accrued expenses) | — | — | — | 851* | — | — | — | 946* | 851 | 946 |
| other_reserves (Valuation allowance (deferred tax assets)) | — | — | — | -455* | — | — | — | -455* | -455 | -455 |

Gross margin by quarter: FY2011Q1 +16.0%, FY2011Q2 +19.8%, FY2011Q3 +17.8%, FY2011Q4 +20.1%, FY2012Q1 +16.2%, FY2012Q2 +21.7%, FY2012Q3 +20.6%, FY2012Q4 +18.3%

Quarter-on-quarter change: revenue FY2011Q2 +22.5%; revenue FY2011Q3 -1.3%; revenue FY2011Q4 +0.9%; revenue FY2012Q1 -3.1%; revenue FY2012Q2 +12.3%; revenue FY2012Q3 -5.3%; revenue FY2012Q4 +2.9%

Sum checks: gross_profit FY2011: quarters add to 24,707, full year 25,757
Quotes that failed the check (value dropped): none
Copier says not printed: accrued_liabilities (no total printed), balance-sheet items at quarter ends, operating_cash_flow quarterly, cogs Q1-Q3, operating_income Q1-Q3

## Nonfinancial measures vs revenue (Brazel et al. 2009)

Revenue FY2011 133,296 -> FY2012 144,963: growth +8.8%

| measure | unit | FY2011 | FY2012 | growth | gap (revenue growth - measure growth) | lines |
|---|---|---|---|---|---|---|
| employees (total, at year end) | people | — | 925 | — | — | — / 442 |
| employees (permanent, at year end) | people | — | 790 | — | — | — / 442 |
| employees (temporary, at year end) | people | — | 135 | — | — | — / 442 |
| employees in manufacturing and manufacturing support | people | — | 643 | — | — | — / 443 |
| employees in engineering | people | — | 71.00 | — | — | — / 443 |
| employees in administrative and marketing | people | — | 76.00 | — | — | — / 443 |
| employees added during year | people | — | 84.00 | — | — | — / 442 |
| property locations | locations | — | 5.00 | — | — | — / 918 |
| building square feet - City X, State S (owned) | square feet | — | 235,000 | — | — | — / 928 |
| building square feet - Victor, State S (leased) | square feet | — | 19,000 | — | — | — / 933 |
| building square feet - Rochester, State S (leased) | square feet | — | 47,000 | — | — | — / 938 |
| building square feet - Albuquerque, New Mexico (owned) | square feet | — | 72,000 | — | — | — / 943 |
| building square feet - Bell Gardens, California (leased) | square feet | — | 42,000 | — | — | — / 948 |

Quotes that failed the check (value dropped): none
Looked for, not found: fiscal-2011 employee count (not printed in this document), fiscal-2011 square footage or location count, number of customers, units produced or shipped, production capacity, patents (document states none held related to EMS)

# n059: tables from 10K_FY2012 only (run t1)

## Quarterly table (units: dollars)

Quarterly note found: False (line 0). * = computed by the program (Q4 = full year - Q1..Q3 for flows; Q4 end = year end for balances). — = not printed in this 10-K.

| item | FY2011Q1 | FY2011Q2 | FY2011Q3 | FY2011Q4 | FY2012Q1 | FY2012Q2 | FY2012Q3 | FY2012Q4 | FY2011 | FY2012 |
|---|---|---|---|---|---|---|---|---|---|---|
| revenue (Revenue, Net) | — | — | — | — | — | — | — | — | 193,391 | 193,692 |
| cogs (Cost of Goods Sold) | — | — | — | — | — | — | — | — | 136,925 | 0.00 |
| gross_profit | — | — | — | — | — | — | — | — | 56,466 | 193,692 |
| operating_income (Loss from Operations) | — | — | — | — | — | — | — | — | -2,566,892 | -4,744,100 |
| net_income (Net Loss) | — | — | — | — | — | — | — | — | -2,553,465 | -4,755,050 |
| operating_cash_flow (Cash Used in Operating Activities) | — | — | — | — | — | — | — | — | -1,469,173 | -1,044,105 |
| accounts_receivable | — | — | — | 18,909* | — | — | — | 115,687* | 18,909 | 115,687 |
| accrued_liabilities_2 (Accounts payable and accrued expenses) | — | — | — | 179,304* | — | — | — | 109,568* | 179,304 | 109,568 |
| other_reserves (Less valuation allowance (deferred tax assets)) | — | — | — | -1,935,133* | — | — | — | -3,817,895* | -1,935,133 | -3,817,895 |

Sum checks: all printed quarters add to the full year
Quotes that failed the check (value dropped): none
Copier says not printed: quarterly data (no quarterly financial data note printed), allowance_doubtful_accounts, inventory_total, inventory_raw_materials, inventory_wip, inventory_finished_goods, inventory_reserve, warranty_reserve, accrued_liabilities

## Nonfinancial measures vs revenue (Brazel et al. 2009)

Revenue FY2011 193,391 -> FY2012 193,692: growth +0.2%

| measure | unit | FY2011 | FY2012 | growth | gap (revenue growth - measure growth) | lines |
|---|---|---|---|---|---|---|
| employees (full-time, as of filing) | people | — | 2.00 | — | — | — / 262 |
| facility square footage (operations facility, Scottsdale AZ) | square feet | — | 5,000 | — | — | — / 639 |

Quotes that failed the check (value dropped): none
Looked for, not found: fiscal-2011 employee count (not printed in FY2012 10-K), fiscal-2011 facility square footage in this document, number of stores/plants/offices, units produced or shipped, number of customers, number of issued patents (count not stated), production capacity (only vague "hundreds of units per year" for a third-party foundry)
