"""Drop extra.json name patterns built from company names adopted after T (e.g. 'Steel Connect' for a FY2010 ModusLink case)."""
import json, re, sys
R = "/root/w/repo/data/audit_v5"
case = sys.argv[1]
cj = json.load(open(f"{R}/{case}/external/case.json")); T = cj["T"]
j = json.load(open(f"{R}/raw/submissions_{cj['cik']}.json"))
fn = j.get("formerNames", [])
last_to = max([x.get("to", "")[:10] for x in fn] or [""])
pre = [x["name"] for x in fn if x.get("from", "")[:10] <= T] + ([j["name"]] if last_to <= T else [])
allw = lambda ns: {w.lower() for n in ns for w in re.findall(r"[A-Za-z][A-Za-z']{3,}", n)}
post = allw([j["name"]] + [x["name"] for x in fn]) - allw(pre)
p = f"{R}/{case}/private/extra.json"
ex = json.load(open(p)); keep = []
for e in ex:
    flat = re.sub(r"\\s|\\b|\\w\*|\(\?i\)|\\", "", e["pattern"]).lower()
    if e["replacement"] == "Company A" and flat in post: continue
    keep.append(e)
json.dump(keep, open(p, "w"), indent=1)
print(case, "pre-T names:", pre, "| dropped words:", sorted(post), len(ex) - len(keep))
