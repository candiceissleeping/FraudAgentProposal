import re, os, sys, json, csv
sys.path.insert(0, os.path.dirname(__file__)); import sec
H=os.path.expanduser("~/w")
A=json.load(open(f"{H}/aaer_sec.json"))
STOP=r"\b(inc|corp|corporation|co|company|ltd|llc|lp|l p|plc|holdings?|group|the|de|nv|sa|ag|limited|incorporated)\b"
def norm(s): s=re.sub(r"[^a-z0-9 ]"," ",s.lower().replace("&"," and ")); s=re.sub(STOP," ",s); return " "+re.sub(r"\s+"," ",s).strip()+" "
for r in csv.DictReader(open(f"{H}/sample50_labeled.csv")):
    j,_=sec.subs(int(r["cik"]))
    names=[j["name"]]+[f["name"] for f in j.get("formerNames",[])]
    hits=set()
    for n in names:
        nn=norm(n)
        if len(nn.strip())<4: continue
        for a in A:
            if nn in norm(a["resp"]): hits.add((a["aaer"],a["date"],a["resp"][:120]))
    if hits:
        print(r["n"], r["cik"], names)
        for h in sorted(hits): print("   ", h)
