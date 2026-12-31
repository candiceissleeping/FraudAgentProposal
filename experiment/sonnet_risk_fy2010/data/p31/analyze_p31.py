import json,random,collections,csv
S=json.load(open('/root/w/ana/n21_scores.json'))
x28=set(open('/root/w/x28/cases.txt').read().split())
rows=[]
for r in S:
    j=json.load(open(f"/root/w/out/p31/{r['case']}_peer.json")); r=dict(r)
    r['peer']=float(j['risk'])
    r['rec_p']=(j.get('recognized_company','no') or 'no').strip().lower()[:2]!='no'
    r['mem_p']=str(j.get('used_memory_of_later_events','no')).lower().startswith('yes')
    r['reasons_p']=j['reasons']; rows.append(r)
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
def report(rs,tag):
    print('==',tag,len(rs),'firms',sum(r['group']=='fraud' for r in rs),'fraud')
    for a in ['direct','edirect','agent','peer']: print(' ',a,'AUC %.3f'%auc(rs,a),'within %.1f/%d'%within(rs,a))
    by=collections.defaultdict(list)
    for r in rs: by[r['fc']].append(r)
    G=list(by); random.seed(20261231)
    for a,b in [('peer','direct'),('peer','edirect'),('peer','agent')]:
        d=[]
        for _ in range(2000):
            s=[x for g in random.choices(G,k=len(G)) for x in by[g]]
            if any(r['group']=='fraud' for r in s): d.append(auc(s,a)-auc(s,b))
        d.sort(); n=len(d); print(f'  {a}-{b} {auc(rs,a)-auc(rs,b):+.3f} CI [{d[int(.025*n)]:+.3f},{d[int(.975*n)-1]:+.3f}]')
report(rows,'all 77')
report([r for r in rows if r['case'] in x28],'26 low-memory (x28 sample)')
memg={r['fc'] for r in rows if r['group']=='fraud' and r['mem_p']}
report([r for r in rows if r['fc'] not in memg],'excluding groups where peer-arm fraud run admitted memory')
print('peer recognized fraud',sum(r['rec_p'] for r in rows if r['group']=='fraud'),'/21 ctrl',sum(r['rec_p'] for r in rows if r['group']!='fraud'),'/56; memory frauds',[r['case'] for r in rows if r['mem_p'] and r['group']=='fraud'],'ctrls',[r['case'] for r in rows if r['mem_p'] and r['group']!='fraud'])
import statistics as st
print('median peer fraud %.3f ctrl %.3f; median direct fraud %.3f ctrl %.3f'%(st.median(r['peer'] for r in rows if r['group']=='fraud'),st.median(r['peer'] for r in rows if r['group']!='fraud'),st.median(r['direct'] for r in rows if r['group']=='fraud'),st.median(r['direct'] for r in rows if r['group']!='fraud')))
for r in rows:
    if r['group']=='fraud':
        cs=[c for c in rows if c['fc']==r['fc'] and c['group']!='fraud']
        print(r['case'],r['fc'],'d%.3f p%.3f'%(r['direct'],r['peer']),'ctrl p',[round(c['peer'],3) for c in cs],'ctrl d',[c['direct'] for c in cs])
with open('/root/w/out/p31/scores77_peer.csv','w') as f:
    w=csv.writer(f); w.writerow(['case','group','fraud_case','direct','edirect','agent','peer','peer_recognized','peer_memory'])
    for r in rows: w.writerow([r['case'],r['group'],r['fc'],r['direct'],r['edirect'],r['agent'],r['peer'],r['rec_p'],r['mem_p']])
