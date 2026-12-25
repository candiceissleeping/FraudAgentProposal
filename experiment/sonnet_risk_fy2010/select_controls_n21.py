import sys,json,re,math,csv,os,time,xml.etree.ElementTree as ET
sys.path.insert(0,'/root/w/repo/experiment/sonnet_risk_fy2010'); import sec
H='/root/w'
FR=[('1006892',2010,None),('884940',2010,None),('745308',2010,None),('895642',2010,None),('1129633',2010,None),('805676',2010,None),('913760',2010,None),('914712',2010,None),('701719',2010,None),('1355128',2010,None),('1325702',2011,None),('826773',2011,None),('319815',2011,None),('790703',2011,None),('884624',2011,None),('1223112',2011,None),('1513161',2012,None),('779152',2012,None),('1120295',2012,None),('1092492',2012,None),('902791',2012,None),('1497814',2012,None)]
used=set(map(str,json.load(open(f'{H}/used_ciks.json'))))
bao=set(r['CIK'].lstrip('0') for r in csv.DictReader(open(f'{H}/bao/aaer.csv')) if r.get('CIK'))
for r in csv.DictReader(open('/tmp/used/bao_order.csv')) if os.path.exists('/tmp/used/bao_order.csv') else []:
  for k in r:
    if 'cik' in k.lower() and r[k]: used.add(r[k].lstrip('0'))
A=json.load(open(f'{H}/aaer_sec.json'))
STOP=r"\b(inc|corp|corporation|co|company|ltd|llc|lp|l p|plc|holdings?|group|the|de|nv|sa|ag|limited|incorporated)\b"
def norm(s): s=re.sub(r"[^a-z0-9 ]"," ",s.lower().replace("&"," and ")); s=re.sub(STOP," ",s); return " "+re.sub(r"\s+"," ",s).strip()+" "
AR=[norm(a['resp']) for a in A]
def onaaer(names):
  for n in names:
    nn=norm(n)
    if len(nn.strip())<4: continue
    if any(nn in a for a in AR): return True
  return False
def q(period):
  y,m,d=map(int,period.split('-'))
  # nearest calendar quarter end
  import datetime as dt
  p=dt.date(y,m,d); best=None
  for yy in (y-1,y,y+1):
    for qq,(mm,dd) in enumerate([(3,31),(6,30),(9,30),(12,31)],1):
      e=dt.date(yy,mm,dd); dd_=abs((p-e).days)
      if best is None or dd_<best[0]: best=(dd_,yy,qq)
  return f"CY{best[1]}Q{best[2]}I"
def frame(fq):
  return {str(x['cik']):x['val'] for x in json.loads(sec.get(f"https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/{fq}.json",f"frames/{fq}.json"))['data']}
def siclist(sic):
  out=[];start=0
  while True:
    b=sec.get(f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic}&owner=include&start={start}&count=100&output=atom",f"sic2/{sic}_{start}.xml")
    ids=re.findall(r'<cik>(\d+)</cik>',b.decode('latin1'))
    if not ids: ids=re.findall(r'CIK=(\d{10})',b.decode('latin1'))
    ids=[i.lstrip('0') for i in ids]
    new=[i for i in ids if i not in out]; out+=new
    if len(ids)<100 or not new: break
    start+=100
  return out
def restated(rows,filed):
  y=int(filed[:4])
  return any(r['form'].startswith('8-K') and '4.02' in r.get('items','') and filed<r['filed']<=f"{y+3}{filed[4:]}" for r in rows)
# patch subs to keep items
def subs2(cik):
  j=json.loads(sec.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json",f"subs/{int(cik)}.json"))
  rows=[]
  def add(f):
    for i in range(len(f['form'])):
      rows.append(dict(form=f['form'][i],filed=f['filingDate'][i],period=f['reportDate'][i],acc=f['accessionNumber'][i],doc=f['primaryDocument'][i],items=f.get('items',['']*len(f['form']))[i]))
  add(j['filings']['recent'])
  for x in j['filings'].get('files',[]): add(json.loads(sec.get('https://data.sec.gov/submissions/'+x['name'],'subs/'+x['name'])))
  return j,rows
SICOVR={}
FAO={'895642':396544000}
frcik={c for c,_,_ in FR}
res={}
for c,t,_ in FR:
  j,rows=subs2(c); k=sec.tenk(rows,t); sic=SICOVR.get(c,j.get('sic'))
  fq=q(k['period']); fr=frame(fq)
  fa=FAO.get(c) or fr.get(c)
  if fa is None:
    try:
      facts=json.loads(sec.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(c):010d}.json",f"facts/{c}.json"))
      vals=[v for v in facts['facts']['us-gaap']['Assets']['units']['USD'] if v['end']==k['period']]
      fa=vals[0]['val'] if vals else None
    except Exception as e: fa=None
  if fa is None: print('NO ASSETS',c); continue
  sl=siclist(sic)
  def build(sl): return sorted([(abs(math.log(fr[x]/fa)),x) for x in sl if x in fr and fr[x]>0 and x not in frcik],key=lambda z:z[0])
  c4=build(sl); L3=math.log(3)
  sl3=[]
  for s4 in range(int(sic[:3])*10,int(sic[:3])*10+10):
    if str(s4).zfill(4)!=sic: sl3+=siclist(str(s4).zfill(4))
  c3=[z for z in build(sl3) if z[1] not in set(sl)]
  pool=[(d,x,'sic4') for d,x in c4 if d<=L3]+[(d,x,'sic3') for d,x in c3 if d<=L3]+[(d,x,'sic4>3x') for d,x in c4 if d>L3]
  picks=[];log=[];seen=set()
  for d,x,lev in pool:
    if len(picks)>=3: break
    if x in seen: continue
    seen.add(x); why=None
    if x in used: why='used'
    elif x in bao: why='bao'
    else:
      jj,rr=subs2(x); kk=sec.tenk(rr,t)
      if not kk: why='no10k'
      elif onaaer([jj['name']]+[f['name'] for f in jj.get('formerNames',[])]): why='aaer'
      elif restated(rr,kk['filed']): why='restated'
    log.append((x,round(d,2),why,lev))
    if not why: picks.append(dict(cik=x,name=jj['name'],sic=jj.get('sic'),level=lev,assets=fr[x],logdist=round(d,3),form=kk['form'],period=kk['period'],filed=kk['filed'],acc=kk['acc'],doc=kk['doc']))
  level=None
  res[c]=dict(level=level,name=j['name'],sic=sic,t=t,period=k['period'],filed=k['filed'],acc=k['acc'],doc=k['doc'],assets=fa,frame=fq,nsic=len(sl),picks=picks,log=log)
  print(c,j['name'][:28],sic,t,fq,fa,'sic n',len(sl),'->',[(p['name'][:20],p['level'],p['logdist']) for p in picks],flush=True)
json.dump(res,open('controls.json','w'),indent=1)
