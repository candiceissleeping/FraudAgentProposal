# 簡單判斷步驟示範：c059 vs n059（run t2，各 1 次，2026-12-15）

程式：experiment/audit_v5/judge_simple.py。訊號由程式算，判斷代理人讀訊號、可回原文查證，給單一公司機率；程式核對引文。

結果：c059 p=0.12（引文 11 過 1 不過），n059 p=0.12（10 過）。平手。

## c059 judge_1
```json
{
 "probability": 0.12,
 "summary": "Fiscal 2012 shows receivables (+19.4%) and inventories (+21.3%) growing more than twice as fast as revenue (+8.8%) while year-end backlog fell 22%, and the only explanations are management's general statements about growth and working-capital use; the borrowing base depends on eligible receivables and inventory, which gives a reason to look closer. Operating cash flow ($13.0M) is well above net income ($7.8M), the inventory reserve grew faster than inventory, and the restated gross-profit figures are an income-neutral reclassification, so the overall risk of intentional misstatement looks low to moderate.",
 "issues": [
  {
   "rank": 1,
   "account": "accounts_receivable",
   "signal_ids": [
    "SQ1",
    "SQ3",
    "SQ18"
   ],
   "concern": "Receivables may be overstated, for example through early or fictitious Q3/Q4 sales or slow collections that were not reserved. AR rose 8.1% in Q3 while quarterly revenue fell 5.3%, and year-end AR was 0.63 of Q4 revenue against 0.56 a year earlier. The allowance fell in Q4 (438 to 406) while AR grew.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "MD&A says only that working capital 'used' cash because of higher receivables and inventories. Customer concentration in receivables fell (10% from one customer vs 28% from two), so the build-up is not explained by one large slow payer. Growth at a large industrial customer under a new contract could lengthen collection, but no payment-terms or aging data is given to check this."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1496,
     "quote": "Accounts receivable, net of allowance | 23,193 | 19,423 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1665,
     "quote": "Accounts receivable | (3,871 | ) | (1,656 | ) |",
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
     "line": 2360,
     "quote": "Up to $20.0 million is available through December 17, 2013. The Company may borrow up to the lesser of (i) 85% of eligible receivables",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 2,
   "account": "inventory_total",
   "signal_ids": [
    "SQ2",
    "SQ4",
    "SQ5",
    "SQ6",
    "SQ9",
    "SQ10",
    "SQ11",
    "SQ15"
   ],
   "concern": "Inventory, mainly raw materials and WIP, may be overstated: costs left in inventory instead of cost of sales, or obsolete stock not written down. That would inflate gross profit. Gross inventory rose 21.3% against an 8.8% rise in COGS, and inventory to quarterly COGS went from 0.61 to 0.68, while year-end backlog fell 22% (from $121.5M to $94.8M). WIP rose 19.4% in Q3 while COGS fell.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Management cites growth and 'improvements in purchasing and inventory management', and its risk factors mention buying ahead for limited-supply components. The falling backlog contradicts a growth-driven build-up. Two figures point the other way: the excess/obsolete reserve rose 40.5% (from 897 to 1,260), faster than inventory, and payables rose 2.9M, which partly funded the build. Both are conservative signs."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2206,
     "quote": "Total inventories | 20,608 | 16,990 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 2207,
     "quote": "Reserve for excess/obsolete inventory | (1,260 | ) | (897 | ) |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 425,
     "quote": "Our backlog at the end of fiscal 2012 was 22% lower than at",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1245,
     "quote": "prior fiscal year as well as changes in product mix and improvements in purchasing and inventory management.",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 3,
   "account": "gross_profit",
   "signal_ids": [
    "SX1",
    "SX2",
    "SX3"
   ],
   "concern": "The 10-K FY2012 quarterly note prints FY2011 Q1-Q3 gross profit at the original amounts (4,583 / 6,944 / 6,156) but FY2011 Q4 (7,024) and the full year (25,757) at reclassified amounts. Its four quarters therefore add to 24,707, not 25,757. The 10-Q comparatives (4,804 / 7,361 / 6,570) do add to the year. This could hide a cost shift from cost of sales to S&A that flatters margins.",
   "innocent_explanation": {
    "found": true,
    "type": "verifiable",
    "text": "Net sales and net income are the same in every version, and the 10-K FY2011 note shows the original Q4 gross profit (6,574) and total (about 24,257). So about 1.5M of FY2011 cost was reclassified between cost of sales and S&A to match the current presentation, as the reclassification policy states. The 10-K note was only partly updated. That is a presentation error with no effect on income, not a misstatement of earnings."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 2820,
     "quote": "First 2011 | 28,644 | 4,583 | 1,049 | 0.11 | 0.11 |",
     "check": "pass"
    },
    {
     "doc_id": "10q_2012-02-13_2011-12-30",
     "line": 185,
     "quote": "Gross profit | 5,487 | 4,804 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2011",
     "line": 3438,
     "quote": "6,574 |",
     "check": "fail"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1740,
     "quote": "financial statement line-item to another, without affecting income before or after taxes.",
     "check": "pass"
    }
   ]
  }
 ],
 "signals_dismissed": [
  {
   "signal_ids": [
    "SQ7",
    "SQ16",
    "SQ17",
    "SQ8",
    "SQ14",
    "SQ22",
    "SQ25",
    "SQ36",
    "SQ40",
    "SQ12",
    "SQ19",
    "SQ20"
   ],
   "why": "Quarter-to-quarter swings in inventory components, especially the small finished-goods balance, reverse within the year (Q2 +51% then Q3 -44%), and Q4 inventory fell slightly. They are timing noise and add nothing beyond the year-over-year build already covered in issue 2."
  },
  {
   "signal_ids": [
    "SQ13",
    "SQ23"
   ],
   "why": "In these quarters AR moved less than revenue, which is not the risky direction."
  },
  {
   "signal_ids": [
    "SQ21",
    "SQ24",
    "SQ29",
    "SQ30",
    "SQ32",
    "SQ26",
    "SQ33",
    "SQ34",
    "SQ37",
    "SQ39"
   ],
   "why": "Reserve and allowance gaps are small (2.2% of NI or less), and the inventory reserve and allowance mostly grew, which is conservative. The Q4 allowance decline of 42 is immaterial."
  },
  {
   "signal_ids": [
    "SQ27",
    "SQ28",
    "SQ31",
    "SQ35",
    "SQ38"
   ],
   "why": "Warranty reserve differences are about 1% of NI or less and immaterial."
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
   "why": "Headcount (+10%) and manufacturing staff (+8.8%) grew in line with revenue (+8.8%). Unchanged facilities fit a contract manufacturer with spare capacity, and the AC8 acquisition explains about $3.3M of the growth. No gap between nonfinancial measures and revenue."
  }
 ]
}```

## n059 judge_1
```json
{
 "probability": 0.12,
 "summary": "Development-stage shell whose only 2012 revenue is a Biotech IP licence fee; 60% of the year's revenue ($115,686) falls in Q4 and sits entirely uncollected in year-end receivables (AR up from $18,909 to $115,687), in the same quarter the company issued notes collateralised by those licence receivables, while MD&A says the full $193,692 was 'received'. The amounts are small against a $4.76M net loss driven by a $2.64M goodwill impairment, and the AR-equals-latest-quarter pattern fits a royalty paid quarterly in arrears, so the risk is moderate-low and rests on management's word rather than on contradicting figures.",
 "issues": [
  {
   "rank": 1,
   "account": "revenue / accounts_receivable (Biotech IP licence fees)",
   "signal_ids": [
    "SQ1",
    "SQ2"
   ],
   "concern": "Q4 licence revenue of $115,686 (3.4x Q3, 60% of the year) may be overstated or recognised early, inflating revenue and AR; the receivable is pledged as collateral for Series A notes sold in Q4 2012, giving a motive to show a larger receivable.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "Licence revenue is recognised per agreement terms (FY2011 10-K: quarterly minimum payments by the licensee); AR has equalled the latest quarter's revenue at every quarter-end, consistent with payment one quarter in arrears; management says AR is fully collectible and that licence fees were received in Q1 2013 (amount not given). No explanation of why Q4 revenue jumped, and the licence agreement terms are not disclosed."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 1525,
     "quote": "receivable | 115,687 | 18,909 |",
     "check": "pass"
    },
    {
     "doc_id": "10q_2012-11-19_2012-09-30",
     "line": 127,
     "quote": "Accounts receivable | 33,649 | 18,909 |",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 741,
     "quote": "The Notes are collateralized by our Biotech license fee revenues.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 1981,
     "quote": "At December 31, 2012 and 2011, accounts receivable were considered to be fully collectible.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2011",
     "line": 805,
     "quote": "is recognized in accordance with the terms of the specific agreement, which generally includes a quarterly minimum payment by the",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 2,
   "account": "MD&A cash receipts vs balance sheet",
   "signal_ids": [
    "SQ1"
   ],
   "concern": "MD&A states the full $193,692 of licence fees was received in 2012, but the cash flow statement shows receivables and prepaids rose $119,152, implying only about $97k was collected; the narrative overstates cash collected, and the misstatement direction is toward overstating revenue quality.",
   "innocent_explanation": {
    "found": false,
    "type": "none",
    "text": "Likely loose MD&A wording ('received' for 'earned'); not reconciled anywhere in the filing."
   },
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
    },
    {
     "doc_id": "10K_FY2012",
     "line": 888,
     "quote": "We had no revenues in 2012 other than $193,692 in Biotech IP licensing fees, a 345%",
     "check": "pass"
    }
   ]
  },
  {
   "rank": 3,
   "account": "revenue concentration / description of the Biotech IP arrangement",
   "signal_ids": [],
   "concern": "The 10-K business section says the Biotech IP arrangement is not expected to generate material revenues, yet it is the company's only 2012 revenue and management expects 2013 to exceed 2012; inconsistent descriptions of the sole revenue source make the revenue figures harder to verify.",
   "innocent_explanation": {
    "found": true,
    "type": "management_only",
    "text": "The non-material statement refers to the 20% share from the IP assigned in 2009; the fees come from licence agreements kept by the company (VDF FutureCeuticals). The distinction is plausible but the agreements' terms are not disclosed."
   },
   "evidence": [
    {
     "doc_id": "10K_FY2012",
     "line": 873,
     "quote": "of the Biotech IP. We do not expect this arrangement to generate material revenues.",
     "check": "pass"
    },
    {
     "doc_id": "10K_FY2012",
     "line": 909,
     "quote": "We expect 2013 Biotech IP revenues to",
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
   "why": "Zero differences: AR moved exactly with quarterly revenue (AR equals the quarter's revenue every quarter), consistent with a royalty billed and paid one quarter in arrears."
  },
  {
   "signal_ids": [
    "SB1"
   ],
   "why": "Headcount fell from 3 to 2, but revenue is a passive licence fee that needs no staff; flat revenue against a tiny staff is not informative."
  },
  {
   "signal_ids": [
    "SB2"
   ],
   "why": "Facility unchanged and revenue flat (+0.2%); gap is negligible."
  }
 ]
}```

## c059 signals
# Signals for c059, fiscal 2012 (program output; run t2)

Every figure below was copied from the company's filings with a quote that a program checked, or computed by a program from such figures. Nothing here is a conclusion. Units: thousands.

## S-Q: quarterly expectation gaps (AS 2305), largest first

Expectation: a balance moves with its driver. expected = previous balance x (1 + driver change); difference = actual - expected. Balances are quarter-end to quarter-end; driver changes are quarter flow to quarter flow (or year to year). Reserves and allowances are compared in absolute size. 'share of NI' = difference / |fiscal-year net income|. Ranked by the size of the difference.

| id | item | driver | period | item change | driver change | expected | actual | difference | share of NI | sources |
|---|---|---|---|---|---|---|---|---|---|---|
| SQ1 | accounts_receivable | revenue | FY2012Q3 | +8.1% | -5.3% | 19,877 | 22,678 | 2,801 | +36.1% | 10q_2012-05-10_2012-03-30:129 -> 10q_2012-08-09_2012-06-29:129 |
| SQ2 | inventory_total | cogs | FY2012 vs FY2011 | +21.3% | +8.8% | 18,486 | 20,608 | 2,122 | +27.3% | 10q_2012-02-13_2011-12-30:829 -> 10K_FY2012:2206 |
| SQ3 | accounts_receivable | revenue | FY2012 vs FY2011 | +19.4% | +8.8% | 21,123 | 23,193 | 2,070 | +26.7% | 10q_2012-02-13_2011-12-30:127 -> 10K_FY2012:1496 |
| SQ4 | inventory_wip | cogs | FY2012Q3 | +19.4% | -3.9% | 6,793 | 8,436 | 1,643 | +21.2% | 10q_2012-05-10_2012-03-30:825 -> 10q_2012-08-09_2012-06-29:836 |
| SQ5 | inventory_raw_materials | cogs | FY2012 vs FY2011 | +26.4% | +8.8% | 9,240 | 10,732 | 1,492 | +19.2% | 10q_2012-02-13_2011-12-30:826 -> 10K_FY2012:2202 |
| SQ6 | inventory_total | cogs | FY2012Q3 | +3.3% | -3.9% | 19,334 | 20,786 | 1,452 | +18.7% | 10q_2012-05-10_2012-03-30:827 -> 10q_2012-08-09_2012-06-29:838 |
| SQ7 | inventory_total | cogs | FY2012Q4 | -0.9% | +5.8% | 21,989 | 20,608 | -1,381 | -17.8% | 10q_2012-08-09_2012-06-29:838 -> computed |
| SQ8 | inventory_finished_goods | cogs | FY2012Q3 | -44.0% | -3.9% | 2,519 | 1,468 | -1,051 | -13.5% | 10q_2012-05-10_2012-03-30:826 -> 10q_2012-08-09_2012-06-29:837 |
| SQ9 | inventory_total | cogs | FY2012Q2 | +10.6% | +4.9% | 19,079 | 20,116 | 1,037 | +13.4% | 10q_2012-02-13_2011-12-30:829 -> 10q_2012-05-10_2012-03-30:827 |
| SQ10 | inventory_total | cogs | FY2012Q1 | +7.0% | +1.6% | 17,267 | 18,187 | 920 | +11.9% | computed -> 10q_2012-02-13_2011-12-30:829 |
| SQ11 | inventory_raw_materials | cogs | FY2012Q1 | +12.3% | +1.6% | 8,630 | 9,533 | 903 | +11.6% | computed -> 10q_2012-02-13_2011-12-30:825 |
| SQ12 | inventory_raw_materials | cogs | FY2012Q3 | +4.4% | -3.9% | 10,022 | 10,882 | 860 | +11.1% | 10q_2012-05-10_2012-03-30:823 -> 10q_2012-08-09_2012-06-29:834 |
| SQ13 | accounts_receivable | revenue | FY2012Q2 | +7.9% | +12.3% | 21,828 | 20,979 | -849 | -10.9% | 10q_2012-02-13_2011-12-30:127 -> 10q_2012-05-10_2012-03-30:129 |
| SQ14 | inventory_finished_goods | cogs | FY2012Q2 | +51.2% | +4.9% | 1,818 | 2,621 | 803 | +10.3% | 10q_2012-02-13_2011-12-30:828 -> 10q_2012-05-10_2012-03-30:826 |
| SQ15 | inventory_wip | cogs | FY2012 vs FY2011 | +20.4% | +8.8% | 7,422 | 8,215 | 793 | +10.2% | 10q_2012-02-13_2011-12-30:827 -> 10K_FY2012:2204 |
| SQ16 | inventory_raw_materials | cogs | FY2012Q4 | -1.4% | +5.8% | 11,512 | 10,732 | -780 | -10.1% | 10q_2012-08-09_2012-06-29:834 -> computed |
| SQ17 | inventory_wip | cogs | FY2012Q4 | -2.6% | +5.8% | 8,924 | 8,215 | -709 | -9.1% | 10q_2012-08-09_2012-06-29:836 -> computed |
| SQ18 | accounts_receivable | revenue | FY2012Q1 | +0.1% | -3.1% | 18,822 | 19,439 | 617 | +8.0% | computed -> 10q_2012-02-13_2011-12-30:127 |
| SQ19 | inventory_raw_materials | cogs | FY2012Q2 | +9.4% | +4.9% | 10,001 | 10,427 | 426 | +5.5% | 10q_2012-02-13_2011-12-30:825 -> 10q_2012-05-10_2012-03-30:823 |
| SQ20 | inventory_wip | cogs | FY2012Q2 | +2.1% | +4.9% | 7,261 | 7,068 | -193 | -2.5% | 10q_2012-02-13_2011-12-30:827 -> 10q_2012-05-10_2012-03-30:825 |
| SQ21 | inventory_reserve | inventory_total | FY2012 vs FY2011 | +40.5% | +21.3% | 1,088 | 1,260 | 172 | +2.2% | 10q_2012-02-13_2011-12-30:830 -> 10K_FY2012:2207 |
| SQ22 | inventory_finished_goods | cogs | FY2012 vs FY2011 | -1.0% | +8.8% | 1,825 | 1,661 | -164 | -2.1% | 10q_2012-02-13_2011-12-30:828 -> 10K_FY2012:2205 |
| SQ23 | accounts_receivable | revenue | FY2012Q4 | +2.3% | +2.9% | 23,333 | 23,193 | -140 | -1.8% | 10q_2012-08-09_2012-06-29:129 -> computed |
| SQ24 | inventory_reserve | inventory_total | FY2012Q1 | +20.0% | +7.0% | 960 | 1,076 | 116 | +1.5% | computed -> 10q_2012-02-13_2011-12-30:830 |
| SQ25 | inventory_finished_goods | cogs | FY2012Q4 | +13.1% | +5.8% | 1,553 | 1,661 | 108 | +1.4% | 10q_2012-08-09_2012-06-29:837 -> computed |
| SQ26 | allowance_doubtful_accounts | accounts_receivable | FY2012Q1 | +35.1% | +0.1% | 305 | 412 | 107 | +1.4% | computed -> 10q_2012-02-13_2011-12-30:813 |
| SQ27 | warranty_reserve | revenue | FY2012 vs FY2011 | -13.4% | +8.8% | 487 | 388 | -99.21 | -1.3% | 10q_2012-02-13_2011-12-30:1102 -> 10K_FY2012:2520 |
| SQ28 | warranty_reserve | revenue | FY2012Q2 | -10.1% | +12.3% | 465 | 372 | -92.88 | -1.2% | 10q_2012-02-13_2011-12-30:1109 -> 10q_2012-05-10_2012-03-30:1146 |
| SQ29 | inventory_reserve | inventory_total | FY2012Q2 | +3.3% | +10.6% | 1,190 | 1,111 | -79.13 | -1.0% | 10q_2012-02-13_2011-12-30:830 -> 10q_2012-05-10_2012-03-30:828 |
| SQ30 | inventory_reserve | inventory_total | FY2012Q3 | +9.8% | +3.3% | 1,148 | 1,220 | 72.00 | +0.9% | 10q_2012-05-10_2012-03-30:828 -> 10q_2012-08-09_2012-06-29:839 |
| SQ31 | warranty_reserve | revenue | FY2012Q4 | +23.2% | +2.9% | 324 | 388 | 63.91 | +0.8% | 10q_2012-08-09_2012-06-29:1170 -> computed |
| SQ32 | inventory_reserve | inventory_total | FY2012Q4 | +3.3% | -0.9% | 1,210 | 1,260 | 50.45 | +0.7% | 10q_2012-08-09_2012-06-29:839 -> computed |
| SQ33 | allowance_doubtful_accounts | accounts_receivable | FY2012Q4 | -7.3% | +2.3% | 448 | 406 | -41.95 | -0.5% | 10q_2012-08-09_2012-06-29:822 -> computed |
| SQ34 | allowance_doubtful_accounts | accounts_receivable | FY2012 vs FY2011 | +33.1% | +19.4% | 364 | 406 | 41.80 | +0.5% | 10q_2012-02-13_2011-12-30:807 -> 10K_FY2012:2190 |
| SQ35 | warranty_reserve | revenue | FY2012Q3 | -15.3% | -5.3% | 352 | 315 | -37.45 | -0.5% | 10q_2012-05-10_2012-03-30:1146 -> 10q_2012-08-09_2012-06-29:1170 |
| SQ36 | inventory_finished_goods | cogs | FY2012Q1 | +3.3% | +1.6% | 1,704 | 1,733 | 28.67 | +0.4% | computed -> 10q_2012-02-13_2011-12-30:828 |
| SQ37 | allowance_doubtful_accounts | accounts_receivable | FY2012Q3 | +1.9% | +8.1% | 465 | 438 | -26.82 | -0.3% | 10q_2012-05-10_2012-03-30:811 -> 10q_2012-08-09_2012-06-29:822 |
| SQ38 | warranty_reserve | revenue | FY2012Q1 | -7.6% | -3.1% | 434 | 414 | -20.13 | -0.3% | computed -> 10q_2012-02-13_2011-12-30:1109 |
| SQ39 | allowance_doubtful_accounts | accounts_receivable | FY2012Q2 | +4.4% | +7.9% | 445 | 430 | -14.64 | -0.2% | 10q_2012-02-13_2011-12-30:813 -> 10q_2012-05-10_2012-03-30:811 |
| SQ40 | inventory_wip | cogs | FY2012Q1 | +1.5% | +1.6% | 6,932 | 6,921 | -11.17 | -0.1% | computed -> 10q_2012-02-13_2011-12-30:827 |

## S-X: the same figure printed differently, and quarters that do not add up

- SX1: gross_profit FY2011Q1: 10q_2012-02-13_2011-12-30 line 185 = 4,804; 10K_FY2012 line 2820 = 4,583
- SX2: gross_profit FY2011Q2: 10q_2012-05-10_2012-03-30 line 195 = 7,361; 10K_FY2012 line 2819 = 6,944
- SX3: gross_profit FY2011Q3: 10q_2012-08-09_2012-06-29 line 195 = 6,570; 10K_FY2012 line 2818 = 6,156

## S-B: Brazel et al. (2009) revenue growth vs nonfinancial measures

Revenue growth fiscal 2012 vs 2011: +8.8%. gap = revenue growth - measure growth; a positive gap means revenue grew faster than the operating base.
