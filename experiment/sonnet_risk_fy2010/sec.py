import json, os, time, urllib.request, gzip
UA = "academic-research fraud-study admin@example.org"
RAW = os.path.expanduser("~/w/raw")
def get(url, cache=None):
    if cache:
        p = os.path.join(RAW, cache)
        if os.path.exists(p): return open(p, "rb").read()
    for i in range(4):
        try:
            time.sleep(0.15)
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"}), timeout=60)
            b = r.read()
            if r.headers.get("Content-Encoding") == "gzip": b = gzip.decompress(b)
            break
        except Exception as e:
            if i == 3: raise
            time.sleep(2 * (i + 1))
    if cache:
        os.makedirs(os.path.dirname(p) or RAW, exist_ok=True); open(p, "wb").write(b)
    return b
def subs(cik):
    j = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"subs/{cik}.json"))
    rows = []
    def add(f):
        for i in range(len(f["form"])):
            rows.append(dict(form=f["form"][i], filed=f["filingDate"][i], period=f["reportDate"][i],
                             acc=f["accessionNumber"][i], doc=f["primaryDocument"][i]))
    add(j["filings"]["recent"])
    for x in j["filings"].get("files", []):
        add(json.loads(get("https://data.sec.gov/submissions/" + x["name"], "subs/" + x["name"])))
    return j, rows
def fyear(period):  # Compustat convention
    y, m = int(period[:4]), int(period[5:7])
    return y if m >= 6 else y - 1
def tenk(rows, fy):
    ks = [r for r in rows if r["form"] in ("10-K", "10-K405", "10-KSB") and r["period"] and fyear(r["period"]) == fy]
    return min(ks, key=lambda r: r["filed"]) if ks else None
