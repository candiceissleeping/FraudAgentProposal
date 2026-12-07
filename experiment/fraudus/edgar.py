"""Original annual reports from SEC EDGAR, with the financial statement tables kept.

The free 10-K corpus used first drops table contents and exhibits, so the statements are missing from most reports.
Here the complete submission of each original 10-K is downloaded and the main document plus the annual report to
shareholders (Exhibit 13, where older filings put their statements) are turned into plain text.

SEC asks automated clients to declare a contact address. It is read from the environment variable SEC_CONTACT, or
from the untracked file data/fraudus/sec_contact.txt; it is never written into this repository.

  python -m experiment.fraudus.edgar texts     -> data/fraudus/pilot/cases_full/<id>/FY<year>.txt
  python -m experiment.fraudus.edgar check     -> how many reports now contain the statements
"""
import os
import re
import sys
import time
import urllib.request

import pandas as pd
from bs4 import BeautifulSoup

from . import build, secmeta

RAW = f"{build.ROOT}/raw_filings"
FULL = f"{build.ROOT}/pilot/cases_full"
KEEP = re.compile(r"^(10-K|10-K405|10-KT|10-KSB|EX-13)", re.I)


def contact():
    c = os.environ.get("SEC_CONTACT", "").strip()
    path = f"{build.ROOT}/sec_contact.txt"
    if not c and os.path.exists(path):
        c = open(path).read().strip()
    if not c:
        raise SystemExit("No SEC contact address: set SEC_CONTACT or write it to data/fraudus/sec_contact.txt")
    return c


def download(cik, acc):
    path = f"{RAW}/{cik}_{acc}.txt"
    if not os.path.exists(path):
        os.makedirs(RAW, exist_ok=True)
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt"
        req = urllib.request.Request(url, headers={"User-Agent": f"academic-research-script/1.0 {contact()}"})
        for attempt in range(4):
            try:
                body = urllib.request.urlopen(req, timeout=300).read()
                break
            except Exception as ex:
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))
        with open(path, "wb") as fh:
            fh.write(body)
        time.sleep(0.25)   # far below SEC's limit of 10 requests per second
    return open(path, encoding="latin-1").read()


def html_to_text(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for table in reversed(soup.find_all("table")):     # innermost tables first
        lines = []
        for tr in table.find_all("tr"):
            cells = [re.sub(r"\s+", " ", td.get_text(" ")).strip() for td in tr.find_all(["td", "th"])]
            line = " | ".join(c for c in cells if c)
            line = re.sub(r"\$ \| ", "$", line)
            line = re.sub(r" \| ([)%])", r"\1", line)
            if line:
                lines.append(line)
        table.replace_with(soup.new_string("\n" + "\n".join(lines) + "\n"))
    text = soup.get_text("\n")
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def plain_to_text(body):
    body = re.sub(r"</?(PAGE|TABLE|CAPTION|S|C|FN|F\d+)>", "", body)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", body).strip()


def documents(raw):
    """-> list of (type, text) for the parts kept: the 10-K itself and Exhibit 13."""
    out = []
    for doc in re.findall(r"<DOCUMENT>(.*?)</DOCUMENT>", raw, re.S):
        m = re.search(r"<TYPE>([^\n<]+)", doc)
        typ = m.group(1).strip() if m else ""
        if not KEEP.match(typ):
            continue
        body = doc.split("<TEXT>", 1)[-1].rsplit("</TEXT>", 1)[0]
        if re.search(r"^begin \d{3} ", body, re.M) or "<PDF>" in body[:2000]:
            continue                                   # encoded binary attachment
        is_html = bool(re.search(r"<(html|td|div|p|font)\b", body[:200000], re.I))
        out.append((typ, html_to_text(body) if is_html else plain_to_text(body)))
    return out


def report_text(raw, year):
    parts = [f"ANNUAL REPORT (FORM 10-K) FOR THE FISCAL YEAR ENDING IN {year}, AS ORIGINALLY FILED"]
    for typ, text in documents(raw):
        name = "ANNUAL REPORT TO SHAREHOLDERS (EXHIBIT 13)" if typ.upper().startswith("EX-13") else "FORM 10-K"
        parts.append(f"===== {name} =====\n{text}")
    return "\n\n".join(parts)


def original_filing(meta, cik, year):
    """The first annual report filed for the fiscal year ending in `year` (amendments are left out)."""
    fs = [f for f in meta[cik]["annual"] if f["period"][:4] == str(year) and not f["form"].endswith("/A")]
    return min(fs, key=lambda f: f["date"]) if fs else None


def texts():
    key = pd.read_csv(f"{build.ROOT}/pilot/key.csv")
    meta = secmeta.get([int(c) for c in key.cik])
    rows = []
    for r in key.itertuples():
        os.makedirs(f"{FULL}/{r.id}", exist_ok=True)
        for y in range(r.t - build.YEARS + 1, r.t + 1):
            f = original_filing(meta, int(r.cik), y)
            path = f"{FULL}/{r.id}/FY{y}.txt"
            if f is None:
                rows.append({"id": r.id, "year": y, "status": "no original filing listed"})
                continue
            if not os.path.exists(path):
                text = report_text(download(int(r.cik), f["acc"]), y)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            rows.append({"id": r.id, "year": y, "status": "ok", "form": f["form"], "filed": f["date"],
                         "chars": os.path.getsize(path)})
        print(r.id, flush=True)
    os.makedirs(f"{build.OUT}_full", exist_ok=True)
    pd.DataFrame(rows).to_csv(f"{build.OUT}_full/filings.csv", index=False)


def check():
    rows = []
    for d in sorted(os.listdir(FULL)):
        for f in sorted(os.listdir(f"{FULL}/{d}")):
            t = open(f"{FULL}/{d}/{f}", encoding="utf-8").read()
            rows.append({"id": d, "file": f, "chars": len(t),
                         "total_assets": bool(re.search(r"total assets[^\n]{0,60}?\d[\d,]{3,}", t, re.I)),
                         "exhibit_13": "(EXHIBIT 13)" in t,
                         "number_rows": sum(len(re.findall(r"\d[\d,]{2,}", l)) >= 3 for l in t.splitlines())})
    d = pd.DataFrame(rows)
    print("reports:", len(d), "| with a total-assets figure:", int(d.total_assets.sum()),
          "| with Exhibit 13:", int(d.exhibit_13.sum()))
    print("characters per report: median", int(d.chars.median()), "p90", int(d.chars.quantile(.9)), "max", d.chars.max())
    five = d.groupby("id").chars.sum()
    print("five reports together: median", int(five.median()), "p90", int(five.quantile(.9)), "max", five.max(),
          "| cases above 2.2M characters:", int((five > 2_200_000).sum()), "of", len(five))
    d.to_csv(f"{build.OUT}_full/text_check.csv", index=False)


if __name__ == "__main__":
    {"texts": texts, "check": check}[sys.argv[1]]()
