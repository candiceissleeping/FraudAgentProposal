# Build peer ratio tables from SEC XBRL companyfacts (p31 peer-comparison arm).
import sys, json, csv, datetime as dt, statistics as st
sys.path.insert(0, '/root/w/repo/experiment/sonnet_risk_fy2010')
import sec
T = dict(
    rev=['Revenues', 'SalesRevenueNet', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueGoodsNet', 'SalesRevenueServicesNet', 'RevenuesNetOfInterestExpense'],
    cogs=['CostOfRevenue', 'CostOfGoodsSold', 'CostOfGoodsAndServicesSold', 'CostOfServices'],
    gp=['GrossProfit'],
    ni=['NetIncomeLoss', 'ProfitLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic'],
    cfo=['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    assets=['Assets'],
    ar=['AccountsReceivableNetCurrent', 'ReceivablesNetCurrent', 'AccountsNotesAndLoansReceivableNetCurrent'],
    inv=['InventoryNet', 'InventoryFinishedGoodsNetOfReserves'],
    loans=['LoansAndLeasesReceivableNetReportedAmount', 'LoansAndLeasesReceivableNetOfDeferredIncome', 'LoansAndLeasesReceivableGrossCarryingAmount'],
    allow=['LoansAndLeasesReceivableAllowance', 'FinancingReceivableAllowanceForCreditLosses'],
    prov=['ProvisionForLoanAndLeaseLosses', 'ProvisionForLoanLeaseAndOtherLosses', 'ProvisionForLoanLossesExpensed'],
    intinc=['InterestAndDividendIncomeOperating'],
    prem=['PremiumsEarnedNet'],
)
INSTANT = {'assets', 'ar', 'inv', 'loans', 'allow'}
def D(s): return dt.date.fromisoformat(s)
def facts(cik):
    try: return json.loads(sec.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json", f"facts/{int(cik)}.json"))['facts'].get('us-gaap', {})
    except Exception: return {}
def val(F, key, end):
    e = D(end)
    for tag in T[key]:
        vs = F.get(tag, {}).get('units', {}).get('USD', [])
        c = []
        for v in vs:
            if abs((D(v['end']) - e).days) > 15: continue
            if key not in INSTANT:
                if 'start' not in v: continue
                n = (D(v['end']) - D(v['start'])).days
                if not 330 <= n <= 380: continue
            c.append(v)
        if c: return min(c, key=lambda v: v['filed'])['val']
    return None
def year(F, end):
    x = {k: val(F, k, end) for k in T}
    if x['gp'] is None and x['rev'] is not None and x['cogs'] is not None: x['gp'] = x['rev'] - x['cogs']
    return x
def ratios(cik, period):
    F = facts(cik); p = D(period); p0 = (p - dt.timedelta(days=365)).isoformat()
    a, b = year(F, period), year(F, p0)
    def g(k):
        return a[k] / b[k] - 1 if a[k] is not None and b[k] not in (None, 0) and b[k] > 0 else None
    def r(n, d, x=a):
        return x[n] / x[d] if x[n] is not None and x[d] not in (None, 0) else None
    avgA = (a['assets'] + b['assets']) / 2 if a['assets'] and b['assets'] else a['assets']
    out = dict(
        revenue_growth=g('rev'), receivables_growth=g('ar'), inventory_growth=g('inv'),
        receivables_to_revenue=r('ar', 'rev'), gross_margin=r('gp', 'rev'),
        gross_margin_change=(r('gp', 'rev') - r('gp', 'rev', b)) if r('gp', 'rev') is not None and r('gp', 'rev', b) is not None else None,
        roa=a['ni'] / avgA if a['ni'] is not None and avgA else None,
        accruals_to_assets=(a['ni'] - a['cfo']) / avgA if a['ni'] is not None and a['cfo'] is not None and avgA else None,
        cfo_to_net_income=a['cfo'] / a['ni'] if a['cfo'] is not None and a['ni'] not in (None, 0) else None,
        loan_growth=g('loans'), allowance_to_loans=r('allow', 'loans'),
        provision_to_loans=r('prov', 'loans'),
        allowance_to_loans_change=(r('allow', 'loans') - r('allow', 'loans', b)) if r('allow', 'loans') is not None and r('allow', 'loans', b) is not None else None,
        total_assets=a['assets'])
    return out
LAB = dict(revenue_growth='Revenue growth', receivables_growth='Receivables growth', inventory_growth='Inventory growth',
           receivables_to_revenue='Receivables / revenue', gross_margin='Gross margin', gross_margin_change='Gross margin change (pts)',
           roa='Return on assets', accruals_to_assets='Accruals (net income - operating cash flow) / assets', cfo_to_net_income='Operating cash flow / net income',
           loan_growth='Loan growth', allowance_to_loans='Loan loss allowance / loans', provision_to_loans='Provision / loans',
           allowance_to_loans_change='Allowance / loans change (pts)', total_assets='Total assets (USD)')
def fmt(k, v):
    if v is None: return 'n/a'
    if k == 'total_assets': return f"{v/1e6:,.1f}M"
    if k == 'cfo_to_net_income': return f"{v:.2f}x"
    return f"{v*100:.1f}%"
def table(peers):
    # peers: list of (label, period, ratios)
    rows = ["| Measure | Peer median | Peer low | Peer high | Peers with data |", "|---|---|---|---|---|"]
    for k in LAB:
        vs = [r[k] for _, _, r in peers if r.get(k) is not None]
        if len(vs) < 2: continue
        rows.append(f"| {LAB[k]} | {fmt(k, st.median(vs))} | {fmt(k, min(vs))} | {fmt(k, max(vs))} | {len(vs)} of {len(peers)} |")
    return "\n".join(rows)
if __name__ == '__main__':
    P = list(csv.DictReader(open('/root/w/peer/peers.csv')))
    out = {}
    for p in P:
        out.setdefault(p['group'], []).append((p['name'], p['period'], ratios(p['cik'], p['period'])))
    json.dump(out, open('/root/w/peer/peer_ratios.json', 'w'), indent=1)
    for g, v in sorted(out.items()):
        open(f'/root/w/peer/table_{g}.md', 'w').write(table(v) + "\n")
        print(g, len(v), 'peers;', sum(1 for _, _, r in v if r['revenue_growth'] is not None), 'with revenue growth')
