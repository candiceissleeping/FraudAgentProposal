import csv, gzip, json, os, re, random
D="/tmp/umar/data"; OUT="/tmp/umar/llm/packets"; os.makedirs(OUT,exist_ok=True)
GEN={"inc","corp","corporation","company","co","the","group","holdings","holding","ltd","llc","plc","lp","l.p","trust","international","incorporated","of","and","&","n.v","s.a","sa","nv","limited","technologies","technology","systems","industries","services","financial","bancorp","energy","partners","brands","global","america","american","national","resources","enterprises","capital","properties","realty","pharmaceuticals","therapeutics","bank","communications","solutions","new","first","united","general","health","de","/de/","/md/","/new/"}
def masker(cik):
    d=json.load(open(f"{D}/sub/{cik}.json"))
    names=[d["name"]]+[f["name"] for f in d.get("formerNames",[])]
    words=set(); cs=set()
    for n in names:
        ws=[w.strip(".'") for w in re.split(r"[\s\-,/&\.]+",n) if w.strip(".'")]
        for j,w in enumerate(ws):
            w2=w.lower()
            if w2 in GEN and not (j==0 and len(ws)>1 and w2 not in {"the","first","new","general","co","inc"}): continue
            if len(w2)>=4 and w2 not in GEN: words.add(w2)
            elif len(w2)>=3: cs.update({w2.title(),w2.upper()})
    phrases=[]
    for n in names:
        ws=re.sub(r"/\w+/","",n).replace(",","").split()
        for j in range(2,len(ws)+1): phrases.append(" ".join(ws[:j]).rstrip("."))
    tick=[t for t in d.get("tickers",[]) if len(t)>=2]
    def f(t):
        for p in sorted(set(phrases),key=len,reverse=True):
            if len(p)>=4: t=re.sub(re.escape(p),"[COMPANY]",t,flags=re.I)
        for w in words: t=re.sub(r"\b"+re.escape(w)+r"(?:'s|’s)?\b","[COMPANY]",t,flags=re.I)
        for w in cs: t=re.sub(r"(?<![A-Za-z])"+re.escape(w)+r"(?:'s|’s)?(?![A-Za-z])","[COMPANY]",t)
        for k in tick: t=re.sub(r"(?<![A-Za-z])"+re.escape(k)+r"(?![A-Za-z])","[TICKER]",t)  # case-sensitive
        return t
    return f, sorted(words), tick
def fmt(v): return "n/a" if v is None else f"{v/1e6:,.1f}"
LAB={"TA":"Total assets","TL":"Total liabilities","EQ":"Stockholders' equity","CA":"Current assets","CL":"Current liabilities","CASH":"Cash","AR":"Accounts receivable","INV":"Inventory","REV":"Revenue","COGS":"Cost of revenue","OI":"Operating income","NI":"Net income","OCF":"Operating cash flow","INT":"Interest expense","LTD":"Long-term debt","PPE":"PP&E, net","GW":"Goodwill","RD":"R&D expense","SGA":"SG&A expense","RE":"Retained earnings"}
if __name__=="__main__":
    raw=json.load(open(f"{D}/raw_fin.json")); rat={f"{r['cik']}_{r['fy']}":r for r in csv.DictReader(open(f"{D}/ratios.csv"))}
    def hm(k):
        p=f"{D}/text/{k}.json.gz"
        if not os.path.exists(p): return False
        d=json.load(gzip.open(p,"rt")); return len(d.get("mdna",""))>3000

    test=[r for r in csv.DictReader(open(f"{D}/sample3200.csv")) if r["fy"]=="2023"]
    ok=lambda r: hm(f"{r['cik']}_{r['fy']}") and f"{r['cik']}_{r['fy']}" in raw
    pos=[r for r in test if r["restate"]=="1" and ok(r)]; neg=[r for r in test if r["restate"]=="0" and ok(r)]
    random.seed(20261224); sel=pos+random.sample(neg,100-len(pos)); random.shuffle(sel)
    key=[]
    for i,r in enumerate(sel,1):
        k=f"{r['cik']}_{r['fy']}"; f,words,tick=masker(r["cik"])
        d=json.load(gzip.open(f"{D}/text/{k}.json.gz","rt"))
        fin=raw[k]; rr=rat[k]
        tab="\n".join(f"| {LAB[c]} | {fmt(fin['cur'].get(c))} | {fmt(fin['prior'].get(c))} |" for c in LAB)
        ratios="\n".join(f"- {c}: {'n/a' if rr[c]=='' else round(float(rr[c]),4)}" for c in rr if c not in("cik","fy"))
        txt=f"""FIRM-YEAR U{i:03d} (fiscal year {r['fy']}, period end {r['period']}; company name masked)

## A. Financial statement data (USD millions; current year vs prior year)
| Item | Current | Prior |
|---|---|---|
{tab}

## B. Financial ratios
{ratios}

## C. Critical Audit Matters (auditor's report)
{f(d.get('cam','')) or '(none found)'}

## D. MD&A (Item 7), first 60,000 characters
{f(d['mdna'][:60000])}
"""
        open(f"{OUT}/U{i:03d}.txt","w").write(txt)
        key.append({"id":f"U{i:03d}","cik":r["cik"],"fy":r["fy"],"name":r["name"],"restate":r["restate"],"first402":r["first402"],"masked_words":" ".join(words),"tickers":" ".join(tick)})
    os.makedirs("/tmp/umar/llm",exist_ok=True)
    w=csv.DictWriter(open("/tmp/umar/llm/key.csv","w"),fieldnames=list(key[0]));w.writeheader();w.writerows(key)
    print(len(pos),len(sel))
