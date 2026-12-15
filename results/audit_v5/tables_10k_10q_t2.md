# 兩張表：受測年度 10-K + 10-Q + 前一年 10-K（c059、n059，run t2，2026-12-15）

程式：experiment/audit_v5/tables.py。代理人只抄數字和引文，程式驗證引文並計算。只用 10-K 的版本見 tables_10k_only_t1.md。

# c059: fiscal 2012 tables (run t2)

## Quarterly table (units: thousands; All tables in thousands. inventory_total = gross "Total inventories" from the inventory note (before reserve); balance-sheet "Inventories, net" = total less reserve. FY2011 balances taken from September 30, 2011 comparative columns (allowance and warranty FY2011 from beginning-of-period line of Q1 10-Q). 10-Q/A for June 29, 2012 contains only an exhibit amendment, no financial data.)

10-K quarterly note found: True (line 2785). * = computed by the program (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = year - 9M for flows; Q4 end = year end for balances). — = not printed in these documents.

| item | FY2011Q1 | FY2011Q2 | FY2011Q3 | FY2011Q4 | FY2012Q1 | FY2012Q2 | FY2012Q3 | FY2012Q4 | FY2011 | FY2012 |
|---|---|---|---|---|---|---|---|---|---|---|
| revenue (Net sales) | 28,644 | 35,085 | 34,626 | 34,941 | 33,859 | 38,020 | 36,022 | 37,062 | 133,296 | 144,963 |
| cogs (Cost of sales) | 23,840 | 27,724 | 28,056 | 27,917 | 28,372 | 29,764 | 28,607 | 30,263 | 107,539 | 117,007 |
| gross_profit | 4,804 | 7,361 | 6,570 | 7,024 | 5,487 | 8,256 | 7,415 | 6,799 | 25,757 | 27,956 |
| operating_income (Operating profit) | 1,963 | 3,323 | 2,623 | 2,480 | 954 | 4,486 | 3,536 | 3,220 | 10,389 | 12,191 |
| net_income | 1,049 | 1,747 | 1,333 | 2,631 | 948 | 2,607 | 2,203 | 2,001 | 6,760 | 7,760 |
| operating_cash_flow (Net cash flows from operating activities) | -1,819 | 2,871* | 882* | 10,872* | 2,563 | 3,042* | 1,318* | 6,047* | 12,806 | 12,970 |
| accounts_receivable (Accounts receivable, net of allowance) | — | — | — | 19,423* | 19,439 | 20,979 | 22,678 | 23,193* | 19,423 | 23,193 |
| inventory_raw_materials (Raw materials) | — | — | — | 8,492* | 9,533 | 10,427 | 10,882 | 10,732* | 8,492 | 10,732 |
| inventory_wip (Work-in-process) | — | — | — | 6,821* | 6,921 | 7,068 | 8,436 | 8,215* | 6,821 | 8,215 |
| inventory_finished_goods (Finished goods) | — | — | — | 1,677* | 1,733 | 2,621 | 1,468 | 1,661* | 1,677 | 1,661 |
| inventory_total (Total inventories) | — | — | — | 16,990* | 18,187 | 20,116 | 20,786 | 20,608* | 16,990 | 20,608 |
| inventory_reserve (Reserve for excess/obsolete inventory) | — | — | — | -897* | -1,076 | -1,111 | -1,220 | -1,260* | -897 | -1,260 |
| allowance_doubtful_accounts (Allowance, end of period) | 189 | 289 | 302 | 305* | 412 | 430 | 438 | 406* | 305 | 406 |
| warranty_reserve (Reserve, end of period) | 404 | 413 | 500 | 448* | 414 | 372 | 315 | 388* | 448 | 388 |
| accrued_liabilities_2 (Accrued payroll and related expenses) | — | — | — | 3,092* | 2,837 | 2,707 | 2,987 | 2,676* | 3,092 | 2,676 |
| accrued_liabilities_3 (Other accrued expenses) | — | — | — | 851* | 928 | 775 | 698 | 946* | 851 | 946 |
| other_reserves (Valuation allowance (deferred tax assets)) | — | — | — | -455* | — | — | — | -455* | -455 | -455 |

Gross margin by quarter: FY2011Q1 +16.8%, FY2011Q2 +21.0%, FY2011Q3 +19.0%, FY2011Q4 +20.1%, FY2012Q1 +16.2%, FY2012Q2 +21.7%, FY2012Q3 +20.6%, FY2012Q4 +18.3%

| quarter | WIP / total inventory | inventory / quarterly COGS | AR / quarterly revenue |
|---|---|---|---|
| FY2011Q4 | 40.1% | 0.61 | 0.56 |
| FY2012Q1 | 38.1% | 0.64 | 0.57 |
| FY2012Q2 | 35.1% | 0.68 | 0.55 |
| FY2012Q3 | 40.6% | 0.73 | 0.63 |
| FY2012Q4 | 39.9% | 0.68 | 0.63 |

Quarter-on-quarter change:
- revenue: FY2011Q2 +22.5%, FY2011Q3 -1.3%, FY2011Q4 +0.9%, FY2012Q1 -3.1%, FY2012Q2 +12.3%, FY2012Q3 -5.3%, FY2012Q4 +2.9%
- cogs: FY2011Q2 +16.3%, FY2011Q3 +1.2%, FY2011Q4 -0.5%, FY2012Q1 +1.6%, FY2012Q2 +4.9%, FY2012Q3 -3.9%, FY2012Q4 +5.8%
- accounts_receivable: FY2012Q1 +0.1%, FY2012Q2 +7.9%, FY2012Q3 +8.1%, FY2012Q4 +2.3%
- inventory_total: FY2012Q1 +7.0%, FY2012Q2 +10.6%, FY2012Q3 +3.3%, FY2012Q4 -0.9%
- inventory_wip: FY2012Q1 +1.5%, FY2012Q2 +2.1%, FY2012Q3 +19.4%, FY2012Q4 -2.6%
- inventory_raw_materials: FY2012Q1 +12.3%, FY2012Q2 +9.4%, FY2012Q3 +4.4%, FY2012Q4 -1.4%
- inventory_finished_goods: FY2012Q1 +3.3%, FY2012Q2 +51.2%, FY2012Q3 -44.0%, FY2012Q4 +13.1%
- operating_cash_flow: FY2011Q2 +257.8%, FY2011Q3 -69.3%, FY2011Q4 +1132.7%, FY2012Q1 -76.4%, FY2012Q2 +18.7%, FY2012Q3 -56.7%, FY2012Q4 +358.8%

Sum checks: all printed quarters add to the full year
Same item and period, different number in a later document: gross_profit FY2011Q1: 10q_2012-02-13_2011-12-30 line 185 = 4,804; 10K_FY2012 line 2820 = 4,583; gross_profit FY2011Q2: 10q_2012-05-10_2012-03-30 line 195 = 7,361; 10K_FY2012 line 2819 = 6,944; gross_profit FY2011Q3: 10q_2012-08-09_2012-06-29 line 195 = 6,570; 10K_FY2012 line 2818 = 6,156
Quotes that failed the check (value dropped): none
Copier says not printed: accrued_liabilities (total): no total accrued liabilities line printed in any document; separate lines copied as accrued_liabilities_2/_3, operating_cash_flow for single quarters FY2012Q2-Q4 and FY2011Q2-Q4: only year-to-date cash flows printed, balance items for FY2011Q1-FY2011Q3 other than allowance_doubtful_accounts and warranty_reserve (no comparative balance sheets/inventory notes for those dates), inventory/AR/accrued/allowance/warranty balances for FY2011Q4 other than as FY2011 year end, other_reserves (deferred tax valuation allowance) for FY2012Q1-Q3: not printed in 10-Qs, Schedule II not included in 10-K (no schedules filed), returns/rebates or restructuring reserves: no amounts printed

## Nonfinancial measures vs revenue (Brazel et al. 2009)

Revenue FY2011 133,296 -> FY2012 144,963: growth +8.8%

| measure | unit | FY2011 | FY2012 | growth | gap (revenue growth - measure growth) | lines |
|---|---|---|---|---|---|---|
| employees (total, at year end) | people | 841 | 925 | +10.0% | -1.2% | 312 / 442 |
| employees (permanent, at year end) | people | 719 | 790 | +9.9% | -1.1% | 312 / 442 |
| employees (temporary, at year end) | people | 122 | 135 | +10.7% | -1.9% | 312 / 442 |
| employees added during fiscal year | people | 148 | 84.00 | -43.2% | +52.0% | 312 / 442 |
| employees in manufacturing and manufacturing support | people | 591 | 643 | +8.8% | -0.0% | 312 / 443 |
| employees in engineering | people | 52.00 | 71.00 | +36.5% | -27.8% | 312 / 443 |
| employees in administrative and marketing | people | 76.00 | 76.00 | +0.0% | +8.8% | 312 / 443 |
| locations (owned or leased properties) | locations | 5.00 | 5.00 | +0.0% | +8.8% | 557 / 918 |
| building square feet - City X, State S | square feet | 235,000 | 235,000 | +0.0% | +8.8% | 572 / 928 |
| building square feet - Victor, State S | square feet | 19,000 | 19,000 | +0.0% | +8.8% | 582 / 933 |
| building square feet - Rochester, State S | square feet | 47,000 | 47,000 | +0.0% | +8.8% | 592 / 938 |
| building square feet - Albuquerque, New Mexico | square feet | 72,000 | 72,000 | +0.0% | +8.8% | 602 / 943 |
| building square feet - Bell Gardens, California | square feet | 42,000 | 42,000 | +0.0% | +8.8% | 612 / 948 |

Quotes that failed the check (value dropped): none
Looked for, not found: total square footage (only per-location Building SF printed), patents (company states it holds none related to EMS), production capacity, units produced or shipped, number of customers, full-time employees count for 2012 (FY2012 uses permanent; FY2011 breakdown labeled full-time)

# n059: fiscal 2012 tables (run t2)

## Quarterly table (units: dollars; All documents report in whole dollars. accrued_liabilities_2 is the combined balance-sheet line Accounts payable and accrued expenses (no separate accrued-liabilities total printed). FY2011 year-end AP and accrued expenses: 179,304 in Q1 10-Q and 10-K, 139,453 in Q2/Q3 10-Q comparatives (those docs split out 39,851 payable to related party). In the 10-K the label for line 1548 is split across lines 1546-1547. Schedule II (10-K line 2608-2612) also shows deferred tax valuation allowance end balance 3,817,895 for 2012.)

10-K quarterly note found: False (line 0). * = computed by the program (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = year - 9M for flows; Q4 end = year end for balances). — = not printed in these documents.

| item | FY2011Q1 | FY2011Q2 | FY2011Q3 | FY2011Q4 | FY2012Q1 | FY2012Q2 | FY2012Q3 | FY2012Q4 | FY2011 | FY2012 |
|---|---|---|---|---|---|---|---|---|---|---|
| revenue (Revenue, Net) | 10,438 | 20,553 | 143,491 | 18,909* | 14,435 | 29,922 | 33,649 | 115,686* | 193,391 | 193,692 |
| cogs (Cost of Goods Sold) | 0.00 | 6,925 | 130,000 | 0.00* | 0.00 | — | — | — | 136,925 | 0.00 |
| gross_profit | 10,438 | 13,628 | 13,491 | 18,909* | 14,435 | 29,922 | 33,649 | 115,686* | 56,466 | 193,692 |
| operating_income (Loss from Operations) | -418,167 | -1,247,604 | -522,816 | -378,304* | -783,840 | -536,762 | -371,626 | -3,051,871* | -2,566,892 | -4,744,100 |
| net_income (Net Loss) | -394,510 | -1,250,761 | -526,318 | -381,876* | -787,484 | -540,479 | -375,418 | -3,051,669* | -2,553,465 | -4,755,050 |
| operating_cash_flow (Cash Provided by (Used in) Operating Activities) | -465,669 | -392,505* | -383,728* | -227,271* | -236,355 | -391,624* | -132,409* | -283,717* | -1,469,173 | -1,044,105 |
| accounts_receivable | — | — | — | 18,909* | 14,435 | 29,922 | 33,649 | 115,687* | 18,909 | 115,687 |
| accrued_liabilities_2 (Accounts payable and accrued expenses) | — | — | — | 179,304* | 325,980 | 68,838 | 356,155 | 109,568* | 179,304 | 109,568 |
| other_reserves (Less valuation allowance (deferred tax assets)) | — | — | — | -1,935,133* | — | — | — | -3,817,895* | -1,935,133 | -3,817,895 |

Gross margin by quarter: FY2011Q1 +100.0%, FY2011Q2 +66.3%, FY2011Q3 +9.4%, FY2011Q4 +100.0%, FY2012Q1 +100.0%, FY2012Q2 +100.0%, FY2012Q3 +100.0%, FY2012Q4 +100.0%

| quarter | WIP / total inventory | inventory / quarterly COGS | AR / quarterly revenue |
|---|---|---|---|
| FY2011Q4 | — | — | 1.00 |
| FY2012Q1 | — | — | 1.00 |
| FY2012Q2 | — | — | 1.00 |
| FY2012Q3 | — | — | 1.00 |
| FY2012Q4 | — | — | 1.00 |

Quarter-on-quarter change:
- revenue: FY2011Q2 +96.9%, FY2011Q3 +598.2%, FY2011Q4 -86.8%, FY2012Q1 -23.7%, FY2012Q2 +107.3%, FY2012Q3 +12.5%, FY2012Q4 +243.8%
- cogs: FY2011Q3 +1777.3%, FY2011Q4 -100.0%
- accounts_receivable: FY2012Q1 -23.7%, FY2012Q2 +107.3%, FY2012Q3 +12.5%, FY2012Q4 +243.8%
- operating_cash_flow: FY2011Q2 +15.7%, FY2011Q3 +2.2%, FY2011Q4 +40.8%, FY2012Q1 -4.0%, FY2012Q2 -65.7%, FY2012Q3 +66.2%, FY2012Q4 -114.3%

Sum checks: all printed quarters add to the full year
Same item and period, different number in a later document: none
Quotes that failed the check (value dropped): cogs:FY2012Q2, cogs:FY2012H1, cogs:FY2012Q3, cogs:FY20129M
Copier says not printed: quarterly financial data note: not in 10-K, so no FY2012Q4 / FY2011Q4 values for any item, operating_cash_flow FY2012Q2, FY2012Q3 (10-Qs print only year-to-date), allowance_doubtful_accounts: all periods (notes state no allowance was provided; no amount printed), inventory_total, inventory_raw_materials, inventory_wip, inventory_finished_goods, inventory_reserve: all periods (no inventory on balance sheets, no inventory note), warranty_reserve: all periods, accrued_liabilities (separate total): all periods; only combined Accounts payable and accrued expenses printed, other_reserves (deferred tax valuation allowance) for FY2012Q1-Q3: not printed in 10-Qs, FY2011Q2/Q3/9M balance items: not printed

## Nonfinancial measures vs revenue (Brazel et al. 2009)

Revenue FY2011 193,391 -> FY2012 193,692: growth +0.2%

| measure | unit | FY2011 | FY2012 | growth | gap (revenue growth - measure growth) | lines |
|---|---|---|---|---|---|---|
| employees (full-time, as of filing date) | people | 3.00 | 2.00 | -33.3% | +33.5% | 269 / 262 |
| facility square footage used | square feet | 5,000 | 5,000 | +0.0% | +0.2% | 634 / 639 |

Quotes that failed the check (value dropped): none
Looked for, not found: number of stores/plants/offices (company owns no real property; single facility), units produced or shipped per year (only statement that one system has been sold in total, no annual count), number of issued patents (only patent applications described; one issued U.S. patent mentioned historically, no count by year), customers/subscribers, production capacity
