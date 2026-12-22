import csv, random, os, sys
sys.path.insert(0, os.path.dirname(__file__)); import sec
H=os.path.expanduser("~/w")
lines=[]
for q in (1,2,3,4):
    lines += [l for l in sec.get("", f"idx2011q{q}.idx").decode("latin-1").splitlines() if l.startswith("10-K ")]
ciks = sorted({int(l.split()[-3]) for l in lines})
random.Random(20261222).shuffle(ciks)
EXCL={"6189","6221","6770",""}
w=csv.writer(open(f"{H}/sample50.csv","w")); w.writerow(["n","draw_rank","cik","name","sic","form","period","filed","acc","doc"])
skip=csv.writer(open(f"{H}/sample50_skipped.csv","w")); skip.writerow(["draw_rank","cik","name","sic","reason"])
n=0
for i,c in enumerate(ciks,1):
    try: j,rows=sec.subs(c)
    except Exception as e: skip.writerow([i,c,"","",f"err {e}"]); continue
    sic=j.get("sic") or ""
    if sic in EXCL: skip.writerow([i,c,j["name"],sic,"excluded SIC (ABS/commodity pool/blank check)"]); continue
    k=sec.tenk(rows,2010)
    if not k: skip.writerow([i,c,j["name"],sic,"no original FY2010 10-K"]); continue
    n+=1; w.writerow([n,i,c,j["name"],sic,k["form"],k["period"],k["filed"],k["acc"],k["doc"]])
    if n>=50: break
print("drawn",i,"kept",n, "pool", len(ciks))
