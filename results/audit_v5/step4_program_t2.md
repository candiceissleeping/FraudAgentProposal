# Step 4 用程式算分：c059 vs n059（run t2，填表各 1 次，2026-12-15）

程式：experiment/audit_v5/step4_simple.py（證據清單 + 7/11 版填表提示詞 + step4.py 算分）。

```
c059: scores [2.0, 2.0, 2.0, 2.0, 2.0]
   scored           2.0  Inventory (WIP, raw materials) build-up vs cost of sales and adequacy of excess/
   scored           2.0  Revenue cut-off and receivable collectability (receivables grew faster than sale
   scored           2.0  AC8 goodwill and customer-relationship intangible not impaired despite AC8 missi
   immaterial         -  Warranty reserve provision cut and accrued payroll/bonus decline
   scored           2.0  Realisability of deferred tax assets (NOL carryforwards) and valuation allowance
   scored           2.0  Fiscal-2011 quarterly gross profit in FY2012 10-K differs from 10-Q comparatives
n059: scores [2.0, 2.0, 2.0, 1.5, 0.6]
   scored           2.0  Q4 2012 Biotech IP licensing revenue fully held in year-end accounts receivable 
   scored           0.6  Full write-off of Cornerstone goodwill at 2012-12-31 based on a March 2013 resig
   scored           2.0  Cornerstone intellectual property kept at full carrying value (no impairment) af
   scored           2.0  Black-Scholes valuation of warrants, derivative liability and stock-based compen
   scored           1.5  Possible unrecorded year-end accounts payable and accrued expenses (consultants,
c059 vs n059: first higher
```

## c059 form
```json
{
 "total_assets_usd": 88964000,
 "pretax_income_usd": 12014000,
 "fy_records": [
  "X1",
  "X2",
  "E049"
 ],
 "issues": [
  {
   "issue": "Inventory (WIP, raw materials) build-up vs cost of sales and adequacy of excess/obsolete reserve",
   "account": "Inventories / reserve for excess/obsolete inventory",
   "records": [
    "SQ2",
    "SQ4",
    "SQ5",
    "SQ6",
    "SQ7",
    "SQ8",
    "SQ9",
    "SQ10",
    "SQ11",
    "SQ12",
    "SQ14",
    "SQ15",
    "SQ16",
    "SQ17",
    "SQ19",
    "SQ20",
    "SQ21",
    "SQ22",
    "SQ24",
    "SQ25",
    "SQ29",
    "SQ30",
    "SQ32",
    "SQ36",
    "SQ40",
    "E005",
    "E006",
    "E016",
    "E017",
    "E018",
    "E019",
    "E020",
    "E070",
    "E071",
    "E072",
    "E073",
    "E074",
    "E087",
    "E091",
    "E092",
    "E093",
    "E094",
    "E095"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E005",
     "E093"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 2122000,
    "mid_usd": 1061000,
    "unquantifiable": false,
    "formula": "low = 0 (H1 untested, E070); high = FY2012 inventory 20,608k - COGS-implied 18,486k = 2,122k (SQ2, E017); mid = (0+2,122k)/2",
    "records": [
     "SQ2",
     "E017",
     "E070"
    ]
   }
  },
  {
   "issue": "Revenue cut-off and receivable collectability (receivables grew faster than sales; allowance with no write-offs)",
   "account": "Accounts receivable, net of allowance / net sales",
   "records": [
    "SQ1",
    "SQ3",
    "SQ13",
    "SQ18",
    "SQ23",
    "SQ26",
    "SQ33",
    "SQ34",
    "SQ37",
    "SQ39",
    "E001",
    "E002",
    "E003",
    "E004",
    "E007",
    "E008",
    "E021",
    "E022",
    "E023",
    "E024",
    "E025",
    "E075",
    "E076",
    "E077",
    "E086",
    "E096",
    "E097",
    "E098",
    "E099",
    "E100"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E007"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 2070000,
    "mid_usd": 1035000,
    "unquantifiable": false,
    "formula": "low = 0 (H2 untested, E075); high = FY2012 AR 23,193k - revenue-implied 21,123k = 2,070k (SQ3, E021); mid = (0+2,070k)/2",
    "records": [
     "SQ3",
     "E021",
     "E075"
    ]
   }
  },
  {
   "issue": "AC8 goodwill and customer-relationship intangible not impaired despite AC8 missing sales/backlog targets",
   "account": "Goodwill / customer-based intangible (AC8)",
   "records": [
    "E009",
    "E010",
    "E011",
    "E026",
    "E027",
    "E028",
    "E029",
    "E030",
    "E078",
    "E079",
    "E080",
    "E081"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E010",
     "E030"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 13810000,
    "mid_usd": 6905000,
    "unquantifiable": true,
    "formula": "impairment not measurable from notes; low = 0 (no impairment indicator measured, E078); high = goodwill carrying amount 13,810k (E026); mid = 13,810k/2",
    "records": [
     "E026",
     "E078"
    ]
   }
  },
  {
   "issue": "Warranty reserve provision cut and accrued payroll/bonus decline",
   "account": "Warranty reserve / accrued payroll and related expenses",
   "records": [
    "SQ27",
    "SQ28",
    "SQ31",
    "SQ35",
    "SQ38",
    "E012",
    "E013",
    "E031",
    "E032",
    "E033",
    "E082",
    "E083",
    "E084",
    "E101",
    "E102",
    "E103"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E012"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 515000,
    "mid_usd": 257500,
    "unquantifiable": false,
    "formula": "low = 0 (H4 refuted, E082); high = warranty shortfall vs sales 487k-388k = 99k (SQ27) + accrued payroll decline 3,092k-2,676k = 416k (E032) = 515k; mid = 515k/2",
    "records": [
     "SQ27",
     "E032",
     "E082"
    ]
   }
  },
  {
   "issue": "Realisability of deferred tax assets (NOL carryforwards) and valuation allowance",
   "account": "Deferred income taxes (asset)",
   "records": [
    "E014",
    "E015"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E014"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 5433000,
    "mid_usd": 2716500,
    "unquantifiable": true,
    "formula": "not measurable; low = 0; high = deferred income taxes 5,433k (E015); mid = 5,433k/2",
    "records": [
     "E015"
    ]
   }
  },
  {
   "issue": "Fiscal-2011 quarterly gross profit in FY2012 10-K differs from 10-Q comparatives (cost of sales / S&A classification)",
   "account": "Gross profit (fiscal-2011 quarters)",
   "records": [
    "SX1",
    "SX2",
    "SX3",
    "E034",
    "E035",
    "E036",
    "E037",
    "E038",
    "E088",
    "E089",
    "E090"
   ],
   "direction": "unclear",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E037",
     "E090"
    ]
   },
   "contradiction": {
    "present": true,
    "records": [
     "SX1",
     "E034",
     "E035"
    ],
    "a": {
     "doc_id": "10q_2012-02-13_2011-12-30",
     "line": 185,
     "quote": "Gross profit | 5,487 | 4,804 |",
     "account": "Gross profit",
     "date": "2010-12-31",
     "value": 4804,
     "mult": 1000
    },
    "b": {
     "doc_id": "10K_FY2012",
     "line": 2820,
     "quote": "First 2011 | 28,644 | 4,583 | 1,049 | 0.11 | 0.11 |",
     "account": "Gross profit",
     "date": "2010-12-31",
     "value": 4583,
     "mult": 1000
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 1052000,
    "mid_usd": 526000,
    "unquantifiable": false,
    "formula": "low = 0 (reclassification, income unaffected, E088/E090); high = (4,804-4,583)+(7,361-6,944)+(6,570-6,156) = 1,052k (SX1, SX2, SX3); mid = 1,052k/2",
    "records": [
     "SX1",
     "SX2",
     "SX3",
     "E088"
    ]
   }
  }
 ]
}```
## n059 form
```json
{
 "total_assets_usd": 711750,
 "pretax_income_usd": -4755050,
 "fy_records": [
  "X1",
  "X2"
 ],
 "issues": [
  {
   "issue": "Q4 2012 Biotech IP licensing revenue fully held in year-end accounts receivable with no allowance (cut-off / existence / collectibility)",
   "account": "Accounts receivable / Biotech IP licensing revenue",
   "records": [
    "SQ1",
    "SQ2",
    "SQ3",
    "SQ4",
    "SQ5",
    "E001",
    "E002",
    "E003",
    "E004",
    "E005",
    "E010",
    "E015",
    "E016",
    "E017",
    "E018",
    "E019",
    "E042",
    "E043",
    "E047",
    "E048",
    "E049",
    "E063",
    "E064",
    "E065",
    "E066",
    "E067",
    "E068",
    "E080",
    "E081",
    "E082",
    "E083",
    "E084",
    "E085",
    "E086"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E010",
     "E017",
     "E066",
     "E083"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 115687,
    "mid_usd": 57843.5,
    "unquantifiable": false,
    "formula": "low = 0 (receivable may be fully valid); high = year-end accounts receivable 115,687 (equal to Q4 revenue 115,686 = 193,692 - 78,006 nine-month revenue), entirely uncollected and unreserved; mid = (0 + 115,687) / 2",
    "records": [
     "E004",
     "E015",
     "E048",
     "E086",
     "SQ2"
    ]
   }
  },
  {
   "issue": "Full write-off of Cornerstone goodwill at 2012-12-31 based on a March 2013 resignation (possible big bath / timing)",
   "account": "Goodwill impairment",
   "records": [
    "E006",
    "E007",
    "E020",
    "E021",
    "E022",
    "E023",
    "E069",
    "E070",
    "E087",
    "E088"
   ],
   "direction": "unfavorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E021",
     "E022",
     "E069"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 2637760,
    "mid_usd": 1318880,
    "unquantifiable": false,
    "formula": "low = 0 (impairment correctly recorded in 2012, per step-3 test refuted); high = whole impairment charge 2,637,760 if it belonged in 2013; mid = 2,637,760 / 2",
    "records": [
     "E023",
     "E070",
     "E069"
    ]
   }
  },
  {
   "issue": "Cornerstone intellectual property kept at full carrying value (no impairment) after the same event that wiped out goodwill; acquisition-date allocation set by management",
   "account": "Intellectual property, net",
   "records": [
    "E008",
    "E009",
    "E024",
    "E025",
    "E026",
    "E027",
    "E071",
    "E072",
    "E073",
    "E089",
    "E090",
    "E091"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E027",
     "E071",
     "E090"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 494580,
    "mid_usd": 247290,
    "unquantifiable": false,
    "formula": "low = 0 (IP recoverable); high = full net carrying value 494,580 (would fully impair; equity 178,801 would turn negative); mid = 494,580 / 2",
    "records": [
     "E009",
     "E025",
     "E089"
    ]
   }
  },
  {
   "issue": "Black-Scholes valuation of warrants, derivative liability and stock-based compensation using a management-set $0.41 share value",
   "account": "Derivative liability / stock-based compensation expense",
   "records": [
    "E011",
    "E012",
    "E033",
    "E034",
    "E035",
    "E036",
    "E076",
    "E095"
   ],
   "direction": "unclear",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "management_only",
    "records": [
     "E012",
     "E033",
     "E095"
    ]
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 726631,
    "mid_usd": 363315.5,
    "unquantifiable": true,
    "formula": "error not measurable from the notes; upper bound = stock compensation expense 658,381 + year-end derivative liability 68,250 = 726,631; low = 0; mid = 726,631 / 2",
    "records": [
     "E035",
     "E036"
    ]
   }
  },
  {
   "issue": "Possible unrecorded year-end accounts payable and accrued expenses (consultants, professional fees, note interest) with ineffective controls",
   "account": "Accounts payable and accrued expenses",
   "records": [
    "E037",
    "E038",
    "E039",
    "E074",
    "E075",
    "E092",
    "E093",
    "E094",
    "E029"
   ],
   "direction": "favorable",
   "trigger": {
    "present": false,
    "event": "none",
    "records": []
   },
   "explanation": {
    "type": "none",
    "records": []
   },
   "contradiction": {
    "present": false,
    "records": [],
    "a": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    },
    "b": {
     "doc_id": "",
     "line": 0,
     "quote": "",
     "account": "",
     "date": "",
     "value": 0,
     "mult": 1
    }
   },
   "self_corrected": false,
   "amount": {
    "low_usd": 0,
    "high_usd": 246587,
    "mid_usd": 123293.5,
    "unquantifiable": true,
    "formula": "not measurable; upper bound = Q3 balance 356,155 - year-end balance 109,568 = 246,587 (drop in AP and accrued expenses); low = 0; mid = 246,587 / 2",
    "records": [
     "E037",
     "E092"
    ]
   }
  }
 ]
}```
