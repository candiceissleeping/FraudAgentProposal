"""Count how many companies on the AAER fraud list have annual reports in the indexed 10-K corpus.

  python -I experiment/fraudus/aaer_overlap.py data/fraudus
"""
import sys, glob, json, re, collections, pandas as pd
root = sys.argv[1]
cols = ["dir_year", "split", "filename", "cik", "year", "offset", "nbytes", "chars", "chars_7", "chars_8"]
idx = pd.concat([pd.read_csv(f, names=cols) for f in glob.glob(f"{root}/index/*.csv")], ignore_index=True)
idx["cik"] = pd.to_numeric(idx.cik, errors="coerce"); idx["year"] = pd.to_numeric(idx.year, errors="coerce")
print("filings", len(idx), "companies", idx.cik.nunique(), "years", int(idx.year.min()), int(idx.year.max()))
print("empty filings (<5,000 chars):", int((idx.chars < 5000).sum()))
# what does `year` mean? look at kept filings
n = 0
for f in sorted(glob.glob(f"{root}/aaer_filings/2005_*.jsonl")):
    for line in open(f):
        d = json.loads(line)
        txt = (d.get("section_1") or "") + (d.get("section_7") or "")
        m = re.findall(r"(?:fiscal )?year ended \w+ \d{1,2}, (\d{4})", txt)
        print(d["filename"], d["year"], collections.Counter(m).most_common(3))
        n += 1
        if n >= 8: break
    if n >= 8: break
a = pd.read_csv(f"{root}/labels/AAER_firm_year.csv"); a.columns = [c.strip().upper() for c in a.columns]
g = a.groupby("CIK").YEARA.agg(["min", "max"])
per = idx.groupby("cik").year.apply(set)
print("AAER firms:", len(g), "| with any filing in corpus:", int(g.index.isin(per.index).sum()))
rows = []
for cik, (y0, y1) in g.iterrows():
    ys = per.get(cik, set())
    # corpus year = filing year; the report for fiscal year Y is normally filed in Y+1
    before = sum((y0 - 4 + 1) <= y <= (y0 + 1) for y in ys)       # 5 reports ending with the first misstated year's report
    clean = sum((y0 - 5 + 1) <= y <= y0 for y in ys)              # 5 reports ending just before the first misstated year
    during = sum((y0 + 1) <= y <= (y1 + 1) for y in ys)
    rows.append({"cik": cik, "first": y0, "last": y1, "n_corpus": len(ys), "win5_incl_first": before, "win5_before": clean, "during": during})
r = pd.DataFrame(rows); r.to_csv(f"{root}/aaer_corpus_overlap.csv", index=False)
has = r[r.during > 0]
print("firms with >=1 report covering a misstated year:", len(has))
for k in (1, 2, 3, 4, 5):
    print(f"  and >= {k} reports in the 5-report window ending with the first misstated year's report:", int((has.win5_incl_first >= k).sum()))
print(has.groupby(pd.cut(has["first"], [1970, 1995, 1999, 2004, 2009, 2016])).size().to_string())
ok = has[has.win5_incl_first >= 3]
print("by first year (>=3 reports):", ok.groupby(pd.cut(ok["first"], [1970, 1995, 1999, 2004, 2009, 2016])).size().to_dict())
kept = idx[idx.cik.isin(ok.cik)]
print("median chars per report for these firms:", int(kept.chars.median()), "| p90:", int(kept.chars.quantile(.9)))
