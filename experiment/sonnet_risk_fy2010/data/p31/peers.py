# Peer selection for the peer-comparison arm (p31).
# For each n21 fraud group: 5 peers, same SIC4 (then SIC3) within 3x total assets of the fraud firm,
# same fiscal-year-end quarter, not in the 77-firm sample, not on the Bao or SEC AAER lists,
# no 8-K Item 4.02 within 3 years after the 10-K. The same 5 peers serve the fraud firm and its controls.
import sys, json, csv, math, re, os
sys.path.insert(0, '/root/w/repo/experiment/sonnet_risk_fy2010')
import sec
src = open('/root/w/repo/experiment/sonnet_risk_fy2010/select_controls_n21.py').read()
# reuse helper functions (norm, onaaer, q, frame, siclist, restated, subs2) without running the selection loop
exec(src.split('SICOVR={}')[0])
N21 = '/root/w/repo/experiment/sonnet_risk_fy2010/data/n21/'
cases = list(csv.DictReader(open(N21 + 'cases77.csv')))
fr21 = {r['case']: r for r in csv.DictReader(open(N21 + 'fraud21.csv'))}
sample = {r['cik'] for r in cases}
out = []
for g, f in sorted(fr21.items()):
    c = f['cik']; fa = float(f['assets']); sic = f['sic']
    fq = q(f['period']); fr = frame(fq)
    sl4 = siclist(sic)
    sl3 = []
    for s4 in range(int(sic[:3]) * 10, int(sic[:3]) * 10 + 10):
        if str(s4).zfill(4) != sic: sl3 += siclist(str(s4).zfill(4))
    def build(sl): return sorted([(abs(math.log(fr[x] / fa)), x) for x in sl if x in fr and fr[x] > 0 and x not in sample and x not in bao], key=lambda z: z[0])
    L3 = math.log(3)
    s43 = set(sl4) | set(sl3)
    pool = [(d, x, 'sic4') for d, x in build(sl4) if d <= L3] + [(d, x, 'sic3') for d, x in build(sl3) if d <= L3 and x not in set(sl4)]
    if len(pool) < 8:
        sl2 = []
        for s4 in range(int(sic[:2]) * 100, int(sic[:2]) * 100 + 100):
            if str(s4).zfill(4)[:3] != sic[:3]: sl2 += siclist(str(s4).zfill(4))
        pool += [(d, x, 'sic2') for d, x in build(sl2) if d <= L3 and x not in s43]
        pool += [(d, x, 'sic4>3x') for d, x in build(sl4) if d > L3] + [(d, x, 'sic3>3x') for d, x in build(sl3) if d > L3 and x not in set(sl4)]
    picks = []
    for d, x, lev in pool:
        if len(picks) == 5: break
        try:
            j, rows = subs2(x)
        except Exception as e:
            continue
        k = sec.tenk(rows, int(f['fy']))
        if not k: continue
        names = [j.get('name', '')] + [h.get('name', '') for h in j.get('formerNames', [])]
        if onaaer(names): continue
        if restated(rows, k['filed']): continue
        picks.append(dict(group=g, cik=x, name=j.get('name', ''), sic=j.get('sic', ''), level=lev, assets=fr[x], fraud_assets=fa,
                          logdist=round(d, 3), period=k['period'], filed=k['filed'], acc=k['acc']))
    print(g, sic, len(pool), 'picked', len(picks), [p['level'] for p in picks], flush=True)
    out += picks
with open('/root/w/peer/peers.csv', 'w') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
