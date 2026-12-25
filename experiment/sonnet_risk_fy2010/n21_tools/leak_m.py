import json,re,glob,sys,os
R="/root/w/repo/data/audit_v5"; LOW=json.load(open('/root/w/s/lowfreq2.json'))
for c in sys.argv[1:]:
  cj=json.load(open(f"{R}/{c}/external/case.json")); j=json.load(open(f"{R}/raw/submissions_{cj['cik']}.json"))
  names=[x['name'] for x in j.get('formerNames',[]) if x.get('from','')[:10]<=cj['T']]+[j['name']]
  ws={w for n in names for w in re.findall(r"[A-Za-z]{4,}",n) if LOW.get(w.lower(),0)<20 and w.lower() not in ('corp','group','holdings','incorporated','company','international','technologies','liquidating')}
  tk=set(j.get('tickers',[]))
  txt="\n".join(open(f,errors='replace').read() for f in glob.glob(f"{R}/{c}/store/annual/*.txt")+glob.glob(f"{R}/{c}/store/10q/*.txt"))
  hits={w:len(re.findall(rf"(?i)\b{w}\b",txt)) for w in ws}; hits={k:v for k,v in hits.items() if v}
  th={t:len(re.findall(rf"\b{t}\b",txt)) for t in tk}; th={k:v for k,v in th.items() if v}
  print(c,cj['company'][:25],'| name words left:',hits,'| tickers left:',th)
