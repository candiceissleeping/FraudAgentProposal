import json,csv,random,collections
R='/root/w/repo/data/audit_v5/%s/runs/r50/tables/judge_s12_%d.json'
cases=list(csv.DictReader(open('cases77.csv')))
def J(p):
    try: return json.load(open(p))
    except Exception as e: return None
rows=[]
for c in cases:
    m=c['case']; d=J(f'/root/w/out/n21/{m}_direct.json'); e=J(f'/root/w/out/n21/{m}_edirect.json')
    j=[J(R%(m,k)) for k in (1,2)]
    rec=lambda x: (x.get('recognized_company','no') or 'no').strip().lower()[:2]!='no'
    rows.append(dict(case=m,group=c['group'],fc=c['fraud_case'],name=c['name'],
      direct=float(d['risk']),edirect=float(e['risk']),agent=sum(float(x['probability']) for x in j)/2,
      rec_d=rec(d),rec_e=rec(e),mem_d=str(d.get('used_memory_of_later_events','no')).lower().startswith('yes'),
      mem_e=str(e.get('used_memory_of_later_events','no')).lower().startswith('yes')))
def auc(rs,k):
    P=[r[k] for r in rs if r['group']=='fraud']; N=[r[k] for r in rs if r['group']!='fraud']
    s=sum(1 if p>n else .5 if p==n else 0 for p in P for n in N); return s/(len(P)*len(N))
def within(rs,k):
    w=0;t=0
    by=collections.defaultdict(list)
    for r in rs: by[r['fc']].append(r)
    for g,v in by.items():
        f=[r for r in v if r['group']=='fraud']; cs=[r for r in v if r['group']!='fraud']
        for x in f:
            for y in cs: t+=1; w+= 1 if x[k]>y[k] else .5 if x[k]==y[k] else 0
    return w,t
arms=['direct','edirect','agent']
for a in arms: print(a,'AUC %.3f'%auc(rows,a),'within %.1f/%d'%within(rows,a))
by=collections.defaultdict(list)
for r in rows: by[r['fc']].append(r)
groups=list(by)
random.seed(20261229)
for a,b in [('edirect','direct'),('agent','direct'),('edirect','agent')]:
    diffs=[]
    for _ in range(2000):
        s=[x for g in random.choices(groups,k=len(groups)) for x in by[g]]
        diffs.append(auc(s,a)-auc(s,b))
    diffs.sort(); print(f'{a}-{b} gap {auc(rows,a)-auc(rows,b):+.3f} CI [{diffs[50]:+.3f},{diffs[1949]:+.3f}]')
print('recognized direct: fraud',sum(r['rec_d'] for r in rows if r['group']=='fraud'),'ctrl',sum(r['rec_d'] for r in rows if r['group']!='fraud'))
print('recognized edirect: fraud',sum(r['rec_e'] for r in rows if r['group']=='fraud'),'ctrl',sum(r['rec_e'] for r in rows if r['group']!='fraud'))
print('memory yes direct',[r['case'] for r in rows if r['mem_d']]); print('memory yes edirect',[r['case'] for r in rows if r['mem_e']])
# exclude groups whose fraud firm said memory yes in either arm
mem={r['fc'] for r in rows if r['group']=='fraud' and (r['mem_d'] or r['mem_e'])}
sub=[r for r in rows if r['fc'] not in mem]
print('without memory-yes fraud groups (%d frauds):'%sum(r['group']=='fraud' for r in sub),{a:round(auc(sub,a),3) for a in arms},{a:within(sub,a) for a in arms})
for r in sorted(rows,key=lambda r:r['group']):
    if r['group']=='fraud': print(r['case'],r['name'][:22],r['direct'],r['edirect'],round(r['agent'],3),'mem',int(r['mem_d']),int(r['mem_e']))
json.dump(rows,open('/root/w/ana/n21_scores.json','w'),indent=1)
# tokens
tok=collections.defaultdict(int); na=collections.Counter()
for l in open('/root/w/out/n21/tokens.csv'):
    p=l.strip().split(',')
    if len(p)!=3: continue
    if p[2]=='NA': na[p[1]]+=1; continue
    try: tok[p[1]]+=int(p[2])
    except: pass
print(dict(tok)); print('NA',dict(na))
