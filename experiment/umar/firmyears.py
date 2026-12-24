import json, glob, os, csv, datetime as dt
D="/tmp/umar/data"
fo={int(k):set(v) for k,v in json.load(open(f"{D}/float_ok.json")).items()}
rows=[]
for cik in fo:
    p=f"{D}/sub/{cik}.json"
    if not os.path.exists(p): continue
    d=json.load(open(p))
    sic=d.get("sic") or ""
    parts=[d["filings"]["recent"]]+[json.load(open(f)) for f in glob.glob(f"{D}/sub/{cik}_*.json")]
    tenk=[];k402=[]
    for r in parts:
        for i,form in enumerate(r["form"]):
            if form=="10-K":
                tenk.append((r["reportDate"][i],r["filingDate"][i],r["accessionNumber"][i],r["primaryDocument"][i]))
            if form in("8-K","8-K/A") and "4.02" in (r["items"][i] or ""):
                k402.append(r["filingDate"][i])
    for rep,fil,acc,doc in tenk:
        if not rep: continue
        if not ("2019-06-30"<=rep<="2024-06-29"): continue
        y=int(rep[:4]) if rep[5:7]>="06" else int(rep[:4])-1   # fiscal year (Compustat convention)
        if y<2019 or y>2023: continue
        if y not in fo[cik]: continue
        end=dt.date.fromisoformat(rep); lim=end.replace(year=end.year+2)
        lab=int(any(end.isoformat()<f<=lim.isoformat() for f in k402))
        rows.append(dict(cik=cik,name=d["name"],sic=sic,fy=y,period=rep,filed=fil,acc=acc,doc=doc,restate=lab,
                         first402=min([f for f in k402 if end.isoformat()<f<=lim.isoformat()],default="")))
# one 10-K per cik-fy (first filed)
best={}
for r in sorted(rows,key=lambda r:r["filed"]):
    best.setdefault((r["cik"],r["fy"]),r)
rows=[r for r in best.values() if not r["sic"].startswith("6770")]
w=csv.DictWriter(open(f"{D}/firmyears_all.csv","w"),fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
from collections import Counter
print(len(rows), Counter(r["fy"] for r in rows), Counter((r["fy"],r["restate"]) for r in rows if r["restate"]))
print("pos rate", sum(r["restate"] for r in rows)/len(rows))
