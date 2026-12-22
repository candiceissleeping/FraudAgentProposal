import re, os, sys, json, csv, html
sys.path.insert(0, os.path.dirname(__file__)); import sec
H=os.path.expanduser("~/w"); out=[]
for p in range(0,40):
    h=sec.get(f"https://www.sec.gov/enforcement-litigation/accounting-auditing-enforcement-releases?page={p}", f"aaer/p{p}.html").decode("utf-8","ignore")
    rows=re.findall(r'(?is)<tr[^>]*>(.*?)</tr>',h)[1:]
    if not rows: break
    for r in rows:
        d=re.search(r'datetime="([^"]+)"',r); resp=re.search(r"release-view__respondents'>(.*?)</div>",r,re.S)
        num=re.search(r'AAER-(\d+)',r); link=re.search(r"href='([^']+)'",r)
        out.append(dict(date=d.group(1)[:10] if d else "", aaer=num.group(1) if num else "",
             resp=html.unescape(re.sub("<[^>]+>"," ",resp.group(1))).strip() if resp else "", url=link.group(1) if link else ""))
json.dump(out,open(f"{H}/aaer_sec.json","w"))
nums=[int(o["aaer"]) for o in out if o["aaer"]]
print(len(out), min(nums), max(nums), out[-1]["date"])
