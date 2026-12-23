"""FraudDebate-Agent replication, part 2 input: MD&A (Item 7) features from EDGAR-CORPUS (HF eloukas/edgar-corpus).

Per 10-K: word count, Loughran-McDonald negative / positive / uncertainty / litigious shares, and a hashed
term-frequency vector (used for year-over-year novelty = 1 - cosine with the same CIK's previous filing; the paper
uses FinBERT embeddings, which are too slow on CPU for ~100k documents). Keeps raw Item 7 text for CIKs in --keep.

  python3 -m experiment.fraud_debate.edgar_mdna <year> <outdir> [--keep cik1,cik2,...]
"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import HashingVectorizer

URL = "https://huggingface.co/datasets/eloukas/edgar-corpus/resolve/main/{y}/{s}.jsonl"
LM_CSV = os.path.join(os.path.dirname(__import__("pysentiment2").__file__), "static", "LM.csv")
CATS = ["Negative", "Positive", "Uncertainty", "Litigious"]


def lm_sets():
    import csv
    sets = {c: set() for c in CATS}
    for r in csv.DictReader(open(LM_CSV)):
        for c in CATS:
            if r[c] not in ("0", ""):
                sets[c].add(r["Word"].lower())
    return sets


def main(year, outdir, keep):
    os.makedirs(outdir, exist_ok=True)
    sets = lm_sets()
    hv = HashingVectorizer(n_features=2 ** 18, alternate_sign=False, norm="l2", stop_words="english")
    meta, docs, kept = [], [], {}
    for split in ("train", "validate", "test"):
        p = subprocess.Popen(["curl", "-sL", URL.format(y=year, s=split)], stdout=subprocess.PIPE)
        for line in p.stdout:
            try:
                d = json.loads(line)
            except Exception:
                continue
            t = d.get("section_7") or ""
            words = re.findall(r"[a-z]+", t.lower())
            n = len(words)
            if n < 200:
                continue
            row = {"cik": int(d["cik"]), "year": int(d["year"]), "filename": d["filename"], "n_words": n}
            for c in CATS:
                row["lm_" + c.lower()] = sum(1 for w in words if w in sets[c]) / n
            meta.append(row)
            docs.append(t)
            if row["cik"] in keep:
                kept[d["filename"]] = t
            if len(docs) >= 2000:
                flush(hv, docs, outdir, year)
                docs = []
        p.wait()
    if docs:
        flush(hv, docs, outdir, year)
    json.dump(meta, open(os.path.join(outdir, f"meta_{year}.json"), "w"))
    json.dump(kept, open(os.path.join(outdir, f"kept_{year}.json"), "w"))
    parts = sorted(f for f in os.listdir(outdir) if f.startswith(f"vec_{year}_part"))
    X = sp.vstack([sp.load_npz(os.path.join(outdir, f)) for f in parts]).tocsr()
    sp.save_npz(os.path.join(outdir, f"vec_{year}.npz"), X)
    for f in parts:
        os.remove(os.path.join(outdir, f))
    print(year, len(meta), X.shape, flush=True)


_part = {}


def flush(hv, docs, outdir, year):
    k = _part.get(year, 0)
    _part[year] = k + 1
    X = hv.transform(docs).astype(np.float32)
    sp.save_npz(os.path.join(outdir, f"vec_{year}_part{k:04d}.npz"), X.tocsr())


if __name__ == "__main__":
    keep = set()
    if "--keep" in sys.argv:
        keep = {int(x) for x in sys.argv[sys.argv.index("--keep") + 1].split(",")}
    main(int(sys.argv[1]), sys.argv[2], keep)
