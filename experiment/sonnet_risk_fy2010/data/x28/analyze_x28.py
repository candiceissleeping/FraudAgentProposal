import json,random,collections,csv
S=json.load(open('/root/w/ana/n21_scores.json'))
cases=open('/root/w/x28/cases.txt').read().split()
rows=[]
for r in S:
    if r['case'] not in cases: continue
    js=[json.load(open(f"/root/w/out/x28/{r['case']}_xj{k}.json")) for k in (1,2)]
    r=dict(r); r['x28']=sum(float(j['risk']) for j in js)/2
    r['rec_x']=any((j.get('recognized_company','no') or 'no').strip().lower()[:2]!='no' for j in js)
    r['mem_x']=any(str(j.get('used_memory_of_later_events','no')).lower().startswith('yes') for j in js)
    r['xj1']=float(js[0]['risk']); r['xj2']=float(js[1]['risk'])
    rows.append(r)
def auc(rs,k):
    P=[r[k] for r in rs if r['group']=='fraud']; N=[r[k] for r in rs if r['group']!='fraud']
    return sum(1 if p>n else .5 if p==n else 0 for p in P for n in N)/(len(P)*len(N))
def within(rs,k):
    w=t=0; by=collections.defaultdict(list)
    for r in rs: by[r['fc']].append(r)
    for v in by.values():
        for x in [r for r in v if r['group']=='fraud']:
            for y in [r for r in v if r['group']!='fraud']: t+=1; w+=1 if x[k]>y[k] else .5 if x[k]==y[k] else 0
    return w,t
print(len(rows),'firms',sum(r['group']=='fraud' for r in rows),'fraud')
for a in ['direct','edirect','agent','x28']: print(a,'AUC %.3f'%auc(rows,a),'within %.1f/%d'%within(rows,a))
by=collections.defaultdict(list)
for r in rows: by[r['fc']].append(r)
G=list(by); random.seed(20261229)
for a,b in [('x28','direct'),('x28','edirect'),('x28','agent')]:
    d=[]
    for _ in range(2000):
        s=[x for g in random.choices(G,k=len(G)) for x in by[g]]
        try: d.append(auc(s,a)-auc(s,b))
        except ZeroDivisionError: pass
    d.sort(); n=len(d); print(f'{a}-{b} {auc(rows,a)-auc(rows,b):+.3f} CI [{d[int(.025*n)]:+.3f},{d[int(.975*n)-1]:+.3f}]')
print('judge agreement corr-ish: mean |xj1-xj2| %.3f'%(sum(abs(r['xj1']-r['xj2']) for r in rows)/len(rows)))
print('x28 recognized fraud',sum(r['rec_x'] for r in rows if r['group']=='fraud'),'ctrl',sum(r['rec_x'] for r in rows if r['group']!='fraud'),'memory',[r['case'] for r in rows if r['mem_x']])
for g in G:
    v=sorted(by[g],key=lambda r:r['group']!='fraud')
    print(g,' | '.join(f"{r['case']}{'*' if r['group']=='fraud' else ''} d{r['direct']:.3f} e{r['edirect']:.3f} a{r['agent']:.3f} x{r['x28']:.3f}" for r in v))
with open('/root/w/out/x28/scores26.csv','w') as f:
    w=csv.writer(f); w.writerow(['case','group','fraud_case','direct','edirect','agent','x28','xj1','xj2','x28_recognized','x28_memory'])
    for r in rows: w.writerow([r['case'],r['group'],r['fc'],r['direct'],r['edirect'],r['agent'],r['x28'],r['xj1'],r['xj2'],r['rec_x'],r['mem_x']])
