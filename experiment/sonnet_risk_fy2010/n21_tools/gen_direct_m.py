"""Write direct (fNN_direct) and direct+evidence (edirect) prompts for m-cases: exactly 3 reasons."""
import json, os, sys, glob, re
R = "/root/w/repo/data/audit_v5"
TPL = open("/root/w/prompts/f05_direct.txt").read()
def files(c):
    rows = json.load(open(f"{R}/{c}/annual/annual.json")); cj = json.load(open(f"{R}/{c}/external/case.json"))
    t = cj["fiscal_year"]; cur = [r for r in rows if r["fy"] == t][0]; prev = [r for r in rows if r["fy"] == t - 1]
    lo = prev[0]["period"] if prev else f"{int(cur['period'][:4])-1}{cur['period'][4:]}"
    q = sorted(f for f in glob.glob(f"{R}/{c}/store/10q/*.txt")
               if lo < os.path.basename(f).split("_")[1][:10] < cur["period"] and os.path.basename(f)[:10] <= cj["T"])
    fs = [f"{R}/{c}/store/annual/FY{t}.txt"] + ([f"{R}/{c}/store/annual/FY{t-1}.txt"] if prev and os.path.exists(f"{R}/{c}/store/annual/FY{t-1}.txt") else []) + q
    return fs, bool(prev)
for c in sys.argv[1:]:
    fs, hasprev = files(c)
    s = TPL.replace("f05", c)
    s = re.sub(r"Files \(plain text\): \n(?:- .*\n)+", "Files (plain text): \n" + "".join(f"- {f}\n" for f in fs), s)
    if not hasprev:
        s = s.replace("the second is the prior year 10-K; the 10-Q files", "the 10-Q files")
    s = s.replace("<up to 3 short reasons, each citing what in the filings drove it>", "<exactly 3 short reasons, most important first, each citing what in the filings drove it>")
    assert "exactly 3" in s
    open(f"/root/w/prompts/{c}_direct.txt", "w").write(s)
    e = open("/root/w/prompts/f05_edirect.txt").read().replace("f05", c)
    e = re.sub(r"Files \(plain text\): \n(?:- .*\n)+", "Files (plain text): \n" + "".join(f"- {f}\n" for f in fs), e)
    if not hasprev: e = e.replace("the second is the prior year 10-K; the 10-Q files", "the 10-Q files")
    e = e.replace("<up to 3 short reasons, each citing what in the filings drove it>", "<exactly 3 short reasons, most important first, each citing what in the filings drove it>")
    assert "exactly 3" in e and "Evidence notes" in e
    open(f"/root/w/prompts/{c}_edirect.txt", "w").write(e)
    print(c, len(fs), "files")
