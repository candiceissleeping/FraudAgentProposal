import csv, gzip, json, os, math, datetime as dt
D="/tmp/umar/data"
C={ "TA":["Assets"],"TL":["Liabilities"],"EQ":["StockholdersEquity","StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
 "CA":["AssetsCurrent"],"CL":["LiabilitiesCurrent"],"CASH":["CashAndCashEquivalentsAtCarryingValue","CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
 "AR":["AccountsReceivableNetCurrent","ReceivablesNetCurrent"],"INV":["InventoryNet"],
 "REV":["Revenues","RevenueFromContractWithCustomerExcludingAssessedTax","RevenueFromContractWithCustomerIncludingAssessedTax","SalesRevenueNet"],
 "NI":["NetIncomeLoss","ProfitLoss"],"OI":["OperatingIncomeLoss"],"OCF":["NetCashProvidedByUsedInOperatingActivities"],
 "INT":["InterestExpense","InterestExpenseNonoperating","InterestExpenseDebt"],"LTD":["LongTermDebtNoncurrent","LongTermDebt"],
 "COGS":["CostOfRevenue","CostOfGoodsAndServicesSold"],"PPE":["PropertyPlantAndEquipmentNet"],"GW":["Goodwill"],
 "PRETAX":["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest","IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
 "TAX":["IncomeTaxExpenseBenefit"],"RD":["ResearchAndDevelopmentExpense"],"SGA":["SellingGeneralAndAdministrativeExpense"],
 "RE":["RetainedEarningsAccumulatedDeficit"]}
FLOW={"REV","NI","OI","OCF","INT","COGS","PRETAX","TAX","RD","SGA"}
def pick(facts,names,end,flow):
    for n in names:
        for unit,vals in facts.get(n,{}).items():
            if unit!="USD": continue
            best=None
            for v in vals:
                if v.get("end")!=end: continue
                if flow:
                    if not v.get("start"): continue
                    days=(dt.date.fromisoformat(end)-dt.date.fromisoformat(v["start"])).days
                    if not 340<=days<=380: continue
                if v.get("form","").startswith("10-K"):
                    if best is None or v["filed"]<best["filed"]: best=v
            if best: return best["val"]
    return None
def near(facts,names,end,flow):
    e=dt.date.fromisoformat(end)
    for d in range(0,8):
        for s in (1,-1):
            x=pick(facts,names,(e+dt.timedelta(days=s*d)).isoformat(),flow)
            if x is not None: return x
    return None
def div(a,b):
    try:
        if a is None or b is None or b==0: return None
        return a/b
    except: return None
def sub(a,b): return None if a is None or b is None else a-b
def feats(cik,period):
    p=f"{D}/facts/{cik}.json.gz"
    if not os.path.exists(p): return None
    f=json.load(gzip.open(p,"rt"))
    e=dt.date.fromisoformat(period); pe=e.replace(year=e.year-1).isoformat()
    cur={k:near(f,v,period,k in FLOW) for k,v in C.items()}
    pri={k:near(f,v,pe,k in FLOW) for k,v in C.items()}
    for z in (cur,pri):
        if z['TL'] is None and z['TA'] is not None and z['EQ'] is not None: z['TL']=z['TA']-z['EQ']
    c,q=cur,pri
    gm=div(sub(c["REV"],c["COGS"]),c["REV"]); gmp=div(sub(q["REV"],q["COGS"]),q["REV"])
    ard=div(c["AR"],c["REV"]); ardp=div(q["AR"],q["REV"])
    it=div(c["COGS"],c["INV"]); itp=div(q["COGS"],q["INV"])
    r={
     "roa":div(c["NI"],c["TA"]),"roe":div(c["NI"],c["EQ"]),"op_margin":div(c["OI"],c["REV"]),"net_margin":div(c["NI"],c["REV"]),
     "gross_margin":gm,"d_gross_margin":sub(gm,gmp),
     "debt_equity":div(c["TL"],c["EQ"]),"liab_assets":div(c["TL"],c["TA"]),"ltd_assets":div(c["LTD"],c["TA"]),"int_cov":div(c["OI"],c["INT"]),
     "current":div(c["CA"],c["CL"]),"quick":div(sub(c["CA"],c["INV"] or 0),c["CL"]),"cash_assets":div(c["CASH"],c["TA"]),
     "ocf_ni":div(c["OCF"],c["NI"]),"ocf_assets":div(c["OCF"],c["TA"]),"accruals":div(sub(c["NI"],c["OCF"]),c["TA"]),
     "ar_days_chg":sub(ard,ardp),"inv_turn_chg":sub(it,itp),"sales_growth":div(sub(c["REV"],q["REV"]),q["REV"]),
     "ar_growth_minus_sales":sub(div(sub(c["AR"],q["AR"]),q["AR"]),div(sub(c["REV"],q["REV"]),q["REV"])),
     "inv_assets":div(c["INV"],c["TA"]),"soft_assets":div(sub(sub(c["TA"],c["PPE"] or 0),c["CASH"] or 0),c["TA"]),
     "gw_assets":div(c["GW"],c["TA"]),"asset_growth":div(sub(c["TA"],q["TA"]),q["TA"]),"sga_sales_chg":sub(div(c["SGA"],c["REV"]),div(q["SGA"],q["REV"])),
     "rd_sales":div(c["RD"],c["REV"]),"log_assets":math.log(c["TA"]) if c["TA"] and c["TA"]>0 else None,"eff_tax":div(c["TAX"],c["PRETAX"]),
     "re_assets":div(c["RE"],c["TA"]),"d_roa":sub(div(c["NI"],c["TA"]),div(q["NI"],q["TA"])),
    }
    return r,cur,pri
if __name__=="__main__":
    rows=list(csv.DictReader(open(f"{D}/sample3200.csv")))
    out=[];raw={}
    for r in rows:
        x=feats(r["cik"],r["period"])
        if x is None: continue
        f,c,q=x; out.append({"cik":r["cik"],"fy":r["fy"],**f}); raw[f"{r['cik']}_{r['fy']}"]={"cur":c,"prior":q}
    w=csv.DictWriter(open(f"{D}/ratios.csv","w"),fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    json.dump(raw,open(f"{D}/raw_fin.json","w"))
    import statistics
    for k in out[0]:
        if k in("cik","fy"):continue
        print(k, sum(o[k] is not None for o in out))
