"""Feasibility count: how many companies filed an 8-K Item 4.02 (non-reliance on previously issued financial
statements), and how many annual reports they filed before it. No model is run.

Company universe: every filer with a total-assets figure in SEC's XBRL `frames` table, 2010-2025.
Per company, the SEC submissions API lists each filing's form type and, for 8-Ks, the item numbers.

  python -m experiment.restatement.sec_events universe   -> data/restatement/ciks.txt
  python -m experiment.restatement.sec_events fetch      -> data/restatement/filings.jsonl
  python -m experiment.restatement.sec_events count      -> results/restatement/feasibility/*.csv
"""
import collections
import concurrent.futures as cf
import json
import os
import sys
import threading
import time
import urllib.request

DATA = "data/restatement"
OUT = "results/restatement/feasibility"
UA = {"User-Agent": "academic-research-script/1.0"}  # no contact details are sent
KEEP = {"8-K", "8-K/A", "10-K", "10-K/A", "10-K405", "10-KT", "20-F", "NT 10-K"}
SINCE = "2009-01-01"
_lock = threading.Lock()
_last = [0.0]


def fetch(url):
    for attempt in range(5):
        with _lock:  # stay under SEC's 10 requests per second
            wait = _last[0] + 0.11 - time.time()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as ex:
            if "404" in repr(ex):
                return None
            time.sleep(3 * (attempt + 1))
    return None


def universe():
    ciks = {}
    for y in range(2010, 2026):
        for q in (1, 2, 3, 4):
            path = f"{DATA}/frames/Assets_CY{y}Q{q}I.json"
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if os.path.exists(path):
                j = json.load(open(path))
            else:
                j = fetch(f"https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/CY{y}Q{q}I.json")
                if j is None:
                    continue
                json.dump(j, open(path, "w"))
            for d in j["data"]:
                ciks[d["cik"]] = d["entityName"]
    with open(f"{DATA}/ciks.txt", "w") as fh:
        fh.write("\n".join(str(c) for c in sorted(ciks)))
    print("companies with a total-assets figure 2010-2025:", len(ciks))


def rows(block, cik):
    for form, date, items, acc, doc, period in zip(block["form"], block["filingDate"], block["items"],
                                                    block["accessionNumber"], block["primaryDocument"],
                                                    block["reportDate"]):
        if form in KEEP and date >= SINCE:
            yield {"cik": cik, "form": form, "date": date, "items": items, "acc": acc, "doc": doc, "period": period}


def one(cik):
    j = fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if j is None:
        return {"cik": cik, "missing": True}
    out = list(rows(j["filings"]["recent"], cik))
    for f in j["filings"].get("files", []):
        if f["filingTo"] >= SINCE:
            older = fetch(f"https://data.sec.gov/submissions/{f['name']}")
            if older:
                out.extend(rows(older, cik))
    return {"cik": cik, "name": j["name"], "sic": j.get("sic"), "category": j.get("category"),
            "tickers": j.get("tickers"), "exchanges": j.get("exchanges"), "filings": out}


def fetch_all(workers=14):
    path = f"{DATA}/filings.jsonl"
    done = set()
    if os.path.exists(path):
        done = {json.loads(l)["cik"] for l in open(path)}
    todo = [int(c) for c in open(f"{DATA}/ciks.txt").read().split() if int(c) not in done]
    print("to fetch:", len(todo), flush=True)
    with open(path, "a") as fh, cf.ThreadPoolExecutor(workers) as ex:
        for i, rec in enumerate(ex.map(one, todo)):
            fh.write(json.dumps(rec) + "\n")
            if i % 200 == 0:
                fh.flush()
                print(i, flush=True)
    print("fetch done", flush=True)


def count():
    import pandas as pd
    os.makedirs(OUT, exist_ok=True)
    comp, ev = [], []
    for line in open(f"{DATA}/filings.jsonl"):
        r = json.loads(line)
        if r.get("missing"):
            continue
        annual = sorted({f["date"] for f in r["filings"] if f["form"] in ("10-K", "10-K405", "10-KT")})
        hits = sorted(f["date"] for f in r["filings"] if f["form"] in ("8-K", "8-K/A") and "4.02" in f["items"])
        comp.append({"cik": r["cik"], "name": r["name"], "sic": r["sic"], "category": r["category"] or "",
                     "listed": bool(r["tickers"]), "n_10k": len(annual), "n_402": len(hits)})
        for d in hits:
            ev.append({"cik": r["cik"], "name": r["name"], "sic": r["sic"], "category": r["category"] or "",
                       "date": d, "year": int(d[:4]), "first": d == hits[0],
                       "n_10k_before": sum(a < d for a in annual),
                       "n_10k_5y_before": sum(str(int(d[:4]) - 5) + d[4:] <= a < d for a in annual)})
    comp, ev = pd.DataFrame(comp), pd.DataFrame(ev)
    ev["spac"] = ev.sic == "6770"  # blank-check companies (the 2021 warrant restatements)
    comp.to_csv(f"{OUT}/companies.csv", index=False)
    ev.to_csv(f"{OUT}/events_402.csv", index=False)
    first = ev[ev["first"]]
    by = first.groupby("year").agg(companies=("cik", "nunique"), spac=("spac", "sum"),
                                   with_3_reports=("n_10k_5y_before", lambda s: int((s >= 3).sum())),
                                   non_spac_with_3=("cik", "size"))
    by["non_spac_with_3"] = first[(~first.spac) & (first.n_10k_5y_before >= 3)].groupby("year").size()
    by["all_filings"] = ev.groupby("year").size()
    by = by.fillna(0).astype(int)
    by.to_csv(f"{OUT}/by_year.csv")
    print("companies fetched:", len(comp), "| filing annual reports (10-K):", int((comp.n_10k > 0).sum()))
    print("companies with at least one Item 4.02 8-K since 2009:", first.cik.nunique())
    print(by.to_string())
    ok = first[(~first.spac) & (first.n_10k_5y_before >= 3)]
    print("non-SPAC first events with >=3 annual reports in the 5 years before:", len(ok))
    for a, b in ((2009, 2020), (2021, 2024), (2025, 2026)):
        print(f"  {a}-{b}:", int(ok.year.between(a, b).sum()))
    size = ok.category.str.replace(r"<br>.*| \|.*", "", regex=True).str.lower().str.strip().replace("", "(not stated)")
    print(size.value_counts().to_string())
    size.value_counts().to_csv(f"{OUT}/by_filer_size.csv")
    # text available without paid sources: EDGAR-CORPUS holds 10-Ks filed up to 2020
    print("  of these, event year <= 2021 (annual reports inside the free 1993-2020 corpus):", int((ok.year <= 2021).sum()))
    if len(sys.argv) > 2:  # a list of tickers held by a second free corpus (recent years)
        held = set(open(sys.argv[2]).read().split())
        tick = {}
        for line in open(f"{DATA}/filings.jsonl"):
            r = json.loads(line)
            if not r.get("missing") and set(r["tickers"] or []) & held:
                tick[r["cik"]] = True
        in2 = ok[ok.cik.isin(tick)]
        print("companies of the recent-years corpus found in the universe:", len(tick), "of", len(held))
        print("  their first events (non-SPAC, >=3 reports):", len(in2), "| 2022-2026:", int((in2.year >= 2022).sum()))
        in2.groupby("year").size().to_csv(f"{OUT}/recent_corpus_events_by_year.csv")


if __name__ == "__main__":
    {"universe": universe, "fetch": fetch_all, "count": count}[sys.argv[1]]()
