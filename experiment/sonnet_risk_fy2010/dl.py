import csv, os, sys, re, html
sys.path.insert(0, os.path.dirname(__file__)); import sec
H=os.path.expanduser("~/w"); OUT=f"{H}/10k"; os.makedirs(OUT,exist_ok=True)
def txt(b):
    s=b.decode("utf-8","ignore")
    s=re.sub(r"(?is)<(script|style).*?</\1>"," ",s); s=re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>","\n",s)
    s=re.sub(r"(?i)</td>"," | ",s); s=re.sub(r"<[^>]+>"," ",s); s=html.unescape(s)
    s=re.sub(r"[ \t\xa0]+"," ",s); s=re.sub(r"\n\s*\n+","\n\n",s); return s.strip()
if __name__=="__main__":
  rows=list(csv.DictReader(open(f"{H}/sample50.csv")))
  for r in rows:
      cik=int(r["cik"]); acc=r["acc"].replace("-","")
      url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{r['doc']}" if r["doc"] else f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['acc']}.txt"
      b=sec.get(url, f"doc/{cik}_{acc}_{r['doc'] or 'full.txt'}")
      t=txt(b); open(f"{OUT}/{int(r['n']):02d}_{cik}_FY2010.txt","w").write(t)
      print(r["n"], cik, r["doc"], len(b), len(t.split()))
