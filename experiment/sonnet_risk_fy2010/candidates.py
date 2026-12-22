import csv, random, re, sys, os
sys.path.insert(0, os.path.dirname(__file__)); import sec
aaer = list(csv.DictReader(open(os.path.expanduser("~/w/bao/aaer.csv"))))
allc = {int(r["CIK"]) for r in aaer}
fr = sorted({int(r["CIK"]) for r in aaer if r["YEARA"] == "2010"})
out = csv.writer(open(os.path.expanduser("~/w/fraud2010.csv"), "w")); out.writerow(["cik","name","sic","form","period","filed","acc","doc","first_misstated_year"])
first = {}
for r in aaer: c=int(r["CIK"]); first[c]=min(first.get(c,9999),int(r["YEARA"]))
ok=0
for c in fr:
    try: j, rows = sec.subs(c)
    except Exception as e: print(c, "err", e); continue
    k = sec.tenk(rows, 2010)
    if not k: print(c, j["name"], "no FY2010 10-K"); continue
    ok+=1; out.writerow([c, j["name"], j.get("sic"), k["form"], k["period"], k["filed"], k["acc"], k["doc"], first[c]])
print("fraud with FY2010 10-K:", ok, "of", len(fr))
# random non-AAER: 10-K filed in 2011 from full index
lines = []
for q in (1,2,3,4):
    t = sec.get(f"https://www.sec.gov/Archives/edgar/full-index/2011/QTR{q}/form.idx", f"idx2011q{q}.idx").decode("latin-1").splitlines()
    lines += [l for l in t if l.startswith("10-K ")]
ciks = sorted({int(l.split()[-3]) for l in lines} - allc)
print("non-AAER 10-K filers in 2011:", len(ciks))
random.Random(20261222).shuffle(ciks)
out2 = csv.writer(open(os.path.expanduser("~/w/random2010.csv"), "w")); out2.writerow(["rank","cik","name","sic","form","period","filed","acc","doc"])
n=0
for i,c in enumerate(ciks[:60],1):
    j, rows = sec.subs(c); k = sec.tenk(rows, 2010)
    if not k: continue
    n+=1; out2.writerow([i,c,j["name"],j.get("sic"),k["form"],k["period"],k["filed"],k["acc"],k["doc"]])
    if n>=20: break
print("random picked", n)
