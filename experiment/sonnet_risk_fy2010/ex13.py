import csv, os, sys, json, re
sys.path.insert(0, os.path.dirname(__file__)); import sec
from dl import txt
H=os.path.expanduser("~/w")
for r in csv.DictReader(open(f"{H}/sample50.csv")):
    cik=int(r["cik"])
    if cik==802681: continue
    acc=r["acc"].replace("-","")
    idx=sec.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['acc']}-index.htm", f"idx/{cik}_{acc}.htm").decode("latin-1")
    rows=re.findall(r'(?is)<tr[^>]*>(.*?)</tr>', idx)
    for row in rows:
        cells=re.findall(r'(?is)<td[^>]*>(.*?)</td>', row)
        if len(cells)<4: continue
        typ=re.sub("<[^>]+>","",cells[3]).strip()
        if typ.upper().startswith("EX-13"):
            href=re.search(r'href="([^"]+)"',cells[2]).group(1)
            b=sec.get("https://www.sec.gov"+href, f"doc/{cik}_{acc}_{href.split('/')[-1]}")
            f=f"{H}/10k/{int(r['n']):02d}_{cik}_FY2010.txt"
            open(f,"a").write(f"\n\n===== {typ} (annual report exhibit, part of this 10-K) =====\n\n"+txt(b))
            print(r["n"],cik,typ,len(txt(b).split()))
