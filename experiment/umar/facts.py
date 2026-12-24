import csv, os, json, time, gzip, urllib.request, concurrent.futures as cf
UA={"User-Agent":"academic-research-script research@example.com"}
OUT="/tmp/umar/data/facts"; os.makedirs(OUT,exist_ok=True)
def job(cik):
    p=f"{OUT}/{cik}.json.gz"
    if os.path.exists(p): return
    for t in range(4):
        try:
            raw=urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json",headers=UA),timeout=90).read(); break
        except Exception as e:
            if "404" in str(e): raw=b"{}"; break
            time.sleep(3*(t+1))
    else: return
    d=json.loads(raw); keep={}
    for tax in ("us-gaap","dei"):
        for c,v in d.get("facts",{}).get(tax,{}).items():
            keep[c]=v["units"]
    json.dump(keep,gzip.open(p,"wt")); time.sleep(0.3)
ciks=sorted({r["cik"] for r in csv.DictReader(open("/tmp/umar/data/docs_needed.csv"))})
with cf.ThreadPoolExecutor(2) as ex: list(ex.map(job,ciks))
print("done",len(ciks))
