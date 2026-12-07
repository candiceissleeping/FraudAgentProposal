"""Collect SEC staff comment letters (EDGAR form type UPLOAD) on Form 10-K filings for a list of companies.

Usage: python find_letters.py <symbols.txt> <out_dir> [min_date]
Writes <out_dir>/letters.jsonl: one record per letter with its text and the related correspondence index.
The SEC requires a declared contact in the User-Agent: set SEC_CONTACT (or SEC_UA) in the environment.
"""
import json
import os
import re
import sys
import time
import urllib.request

UA = os.environ.get("SEC_UA") or "academic-research " + os.environ["SEC_CONTACT"]


def get(url):
    time.sleep(0.15)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def letter_text(cik, acc):
    raw = get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt").decode("latin-1")
    m = re.search(r"<TYPE>TEXT-EXTRACT.*?<TEXT>(.*?)</TEXT>", raw, re.S)
    return m.group(1).strip() if m else None


def main(symbols_path, out_dir, min_date="2022-06-01"):
    os.makedirs(out_dir, exist_ok=True)
    tick = {v["ticker"]: int(v["cik_str"]) for v in json.loads(get("https://www.sec.gov/files/company_tickers.json")).values()}
    n = 0
    with open(os.path.join(out_dir, "letters.jsonl"), "w") as out:
        for sym in open(symbols_path).read().split():
            cik = tick.get(sym) or tick.get(sym.replace(".", "-"))
            if not cik:
                continue
            try:
                sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
                r = sub["filings"]["recent"]
                corr = [{"form": f, "date": d, "accession": a, "doc": p} for f, d, a, p in
                        zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"])
                        if f in ("UPLOAD", "CORRESP") and d >= min_date]
                for c in corr:
                    if c["form"] != "UPLOAD":
                        continue
                    text = letter_text(cik, c["accession"])
                    if text:
                        out.write(json.dumps({"symbol": sym, "cik": cik, "company": sub["name"], "sic": sub.get("sicDescription"),
                                              "date": c["date"], "accession": c["accession"], "text": text, "thread": corr}) + "\n")
                        n += 1
            except Exception as e:  # network failure for one company: continue with the rest
                print("error", sym, repr(e)[:100], flush=True)
    print("letters saved:", n)


if __name__ == "__main__":
    main(*sys.argv[1:])
