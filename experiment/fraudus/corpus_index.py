"""Index the free 10-K text corpus (EDGAR-CORPUS on Hugging Face, 1993-2020) and keep the filings of
companies on the SEC accounting-fraud enforcement (AAER) list. Standard library only; no model is run.

For every filing the index records company id (CIK), year, text length, and its byte position in the source
file, so that any single filing can be fetched later without downloading the whole corpus again.

  python -I experiment/fraudus/corpus_index.py data/fraudus/labels/AAER_firm_year.csv data/fraudus
"""
import csv
import json
import multiprocessing as mp
import os
import sys
import urllib.request

BASE = "https://huggingface.co/datasets/eloukas/edgar-corpus/resolve/main"
UA = {"User-Agent": "academic-research-script/1.0"}
YEARS = range(1993, 2021)
SPLITS = ("train", "validate", "test")


def one(job):
    year, split, ciks, out = job
    idx_path = f"{out}/index/{year}_{split}.csv"
    if os.path.exists(idx_path):
        return year, split, -1
    resp = urllib.request.urlopen(urllib.request.Request(f"{BASE}/{year}/{split}.jsonl", headers=UA), timeout=600)
    offset, n = 0, 0
    tmp = idx_path + ".part"
    with open(tmp, "w", newline="") as fh, open(f"{out}/aaer_filings/{year}_{split}.jsonl", "wb") as keep:
        w = csv.writer(fh)
        for line in resp:
            d = json.loads(line)
            secs = {k: len(v) for k, v in d.items() if k.startswith("section") and isinstance(v, str)}
            w.writerow([year, split, d.get("filename"), d.get("cik"), d.get("year"), offset, len(line),
                        sum(secs.values()), secs.get("section_7", 0), secs.get("section_8", 0)])
            try:
                if int(d.get("cik")) in ciks:
                    keep.write(line)
            except (TypeError, ValueError):
                pass
            offset += len(line)
            n += 1
    os.rename(tmp, idx_path)
    return year, split, n


if __name__ == "__main__":
    labels, out = sys.argv[1], sys.argv[2]
    with open(labels, newline="") as fh:
        rows = list(csv.reader(fh))
    col = [c.strip().upper() for c in rows[0]].index("CIK")
    ciks = frozenset(int(float(r[col])) for r in rows[1:] if r[col].strip())
    print("AAER companies:", len(ciks), flush=True)
    jobs = [(y, s, ciks, out) for y in YEARS for s in SPLITS]
    with mp.Pool(6) as pool:
        for y, s, n in pool.imap_unordered(one, jobs):
            print(y, s, n, flush=True)
    print("index done", flush=True)
