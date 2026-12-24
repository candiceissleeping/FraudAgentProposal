import json, os, time, urllib.request, concurrent.futures as cf
UA={"User-Agent":"academic-research-script research@example.com"}
D="/tmp/umar/data"
def get(url, path=None, tries=5):
    if path and os.path.exists(path): return json.load(open(path))
    for t in range(tries):
        try:
            r=urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=60).read()
            d=json.loads(r)
            if path: open(path,"w").write(json.dumps(d))
            return d
        except Exception as e:
            if '404' in str(e): return None
            time.sleep(2*(t+1))
    return None
float_ok={}
for y in range(2019,2024):
    d=get(f"https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/CY{y}Q2I.json", f"{D}/float_{y}.json")
    for r in d["data"]:
        if r["val"]>=7e8: float_ok.setdefault(r["cik"],set()).add(y)
print("ciks",len(float_ok))
def sub(cik):
    p=f"{D}/sub/{cik}.json"
    d=get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", p)
    if not d: return
    for f in d["filings"].get("files",[]):
        if f["filingTo"]>="2019-01-01":
            get("https://data.sec.gov/submissions/"+f["name"], f"{D}/sub/{cik}_{f['name']}")
    time.sleep(0.25)
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(sub, sorted(float_ok)))
json.dump({k:sorted(v) for k,v in float_ok.items()}, open(f"{D}/float_ok.json","w"))
print("done")
