import csv, os, re, time, gzip, json, urllib.request, concurrent.futures as cf, html as H
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
import warnings; warnings.filterwarnings('ignore')
UA={"User-Agent":"academic-research-script research@example.com"}
OUT="/tmp/umar/data/text"; os.makedirs(OUT,exist_ok=True)
def totext(raw):
    s=BeautifulSoup(raw,"lxml")
    for t in s(["script","style"]): t.decompose()
    for t in s.find_all(style=re.compile(r"display:\s*none",re.I)): t.decompose()
    txt=s.get_text("\n")
    txt=H.unescape(txt).replace("\xa0"," ")
    txt=re.sub(r"[ \t]+"," ",txt); txt=re.sub(r"\n\s*\n+","\n\n",txt)
    return txt
def mdna(t):
    # last 'Item 7.' heading followed by MD&A title, up to Item 7A / Item 8
    ms=[m for m in re.finditer(r"(?im)^\s*item\s*7\s*[\.\:\-–—]?\s*\n?\s*management.{0,5}s\s+discussion",t)]
    if not ms: ms=[m for m in re.finditer(r"(?im)^\s*management.{0,5}s\s+discussion\s+and\s+analysis",t)]
    best=""
    for m in ms:
        rest=t[m.start():]
        e=re.search(r"(?im)^\s*item\s*(7a|8)\s*[\.\:\-–—]?\s",rest[20:])
        seg=rest[:20+e.start()] if e else rest[:300000]
        if len(seg)<3000: continue
        if len(seg)>len(best): best=seg
    return best
def cam(t):
    i=[m.start() for m in re.finditer(r"(?i)critical audit matters?\s*\n",t)]
    out=[]
    for m in re.finditer(r"(?i)critical audit matters?\s*\n",t):
        seg=t[m.start():m.start()+40000]
        e=re.search(r"(?i)/s/\s|we have served as|basis for opinion",seg[100:])
        seg=seg[:100+e.start()] if e else seg[:15000]
        if re.search(r"(?i)communicated|arising from the current period",seg): out.append(seg)
    return "\n\n".join(out)
def job(r):
    key=f"{r['cik']}_{r['fy']}"; p=f"{OUT}/{key}.json.gz"
    if os.path.exists(p): return
    url=f"https://www.sec.gov/Archives/edgar/data/{r['cik']}/{r['acc'].replace('-','')}/{r['doc']}"
    for t in range(4):
        try:
            raw=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=90).read(); break
        except Exception as e:
            err=str(e); time.sleep(3*(t+1))
    else:
        json.dump({"err":err},gzip.open(p,"wt")); return
    t=totext(raw)
    json.dump({"mdna":mdna(t),"cam":cam(t),"len":len(t)},gzip.open(p,"wt"))
    time.sleep(0.3)
if __name__=="__main__":
    import sys
    rows=list(csv.DictReader(open(sys.argv[1])))
    with cf.ProcessPoolExecutor(4) as ex: list(ex.map(job,rows))
    print("done")
