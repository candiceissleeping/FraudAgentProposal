"""Build the pilot cases: fraud companies from the public AAER list and matched non-fraud companies, each with the
annual reports of five fiscal years ending with the target year T. No model is run here.

Fraud case   : T = the first misstated fiscal year on the AAER list; reports for T-4 .. T are in the free corpus.
Control case : a company never on the AAER list, same 2-digit industry code (SIC), reports for the same five years,
               closest in length of the year-T report (length stands in for size; no balance-sheet data pre-2009).
Peers        : for every case, three further never-listed companies of the same 2-digit industry, reports T-1 and T.
               They are the offline "external information" (see pilot.py).

  python -m experiment.fraudus.build select   -> results/fraudus/pilot/cases.csv and key.csv (case -> company id)
  python -m experiment.fraudus.build texts    -> data/fraudus/pilot/cases/<id>/*.txt
"""
import glob
import json
import os
import random
import sys
import types
import urllib.request

import numpy as np
import pandas as pd

from . import secmeta

ROOT = "data/fraudus"
OUT = "results/fraudus/pilot"
KEY = f"{OUT}/key.csv"       # which SEC company each case is; committed so that a fresh checkout can rebuild the texts
SEED = 20261207
N_FRAUD = 30
YEARS = 5
MIN_CHARS = 20_000          # shorter "reports" in the corpus are empty shells or failed extractions
MAX_TOTAL = 2_200_000       # five reports must fit in one prompt so that every arm can be run on every case
N_PEERS = 3
BASE = "https://huggingface.co/datasets/eloukas/edgar-corpus/resolve/main"
UA = {"User-Agent": "academic-research-script/1.0"}
ITEMS = {"1": "Business", "1A": "Risk Factors", "1B": "Unresolved Staff Comments", "2": "Properties",
         "3": "Legal Proceedings", "4": "Mine Safety Disclosures / Submission of Matters to a Vote",
         "5": "Market for Registrant's Common Equity", "6": "Selected Financial Data",
         "7": "Management's Discussion and Analysis", "7A": "Quantitative and Qualitative Disclosures About Market Risk",
         "8": "Financial Statements and Supplementary Data", "9": "Changes in and Disagreements with Accountants",
         "9A": "Controls and Procedures", "9B": "Other Information", "10": "Directors and Executive Officers",
         "11": "Executive Compensation", "12": "Security Ownership", "13": "Certain Relationships",
         "14": "Principal Accountant Fees and Services", "15": "Exhibits and Financial Statement Schedules"}


def index():
    cols = ["dir_year", "split", "filename", "cik", "year", "offset", "nbytes", "chars", "chars_7", "chars_8"]
    idx = pd.concat([pd.read_csv(f, names=cols) for f in sorted(glob.glob(f"{ROOT}/index/*.csv"))], ignore_index=True)
    idx["cik"] = pd.to_numeric(idx.cik, errors="coerce")
    return idx.dropna(subset=["cik"]).astype({"cik": int, "year": int})


def sic2(meta, cik):
    s = (meta.get(cik) or {}).get("sic") or ""
    return s[:2] if len(s) >= 2 else None


def select():
    rng = random.Random(SEED)
    idx = index()
    good = idx[idx.chars >= MIN_CHARS]
    years = good.groupby("cik").year.apply(set)
    chars = good.set_index(["cik", "year"]).chars
    a = pd.read_csv(f"{ROOT}/labels/AAER_firm_year.csv")
    a.columns = [c.strip().upper() for c in a.columns]
    listed = set(a.CIK.astype(int))
    first = a.groupby("CIK").YEARA.min()
    meta = secmeta.load()

    def window(t):
        return set(range(t - YEARS + 1, t + 1))

    def fye_month(cik, t):  # month of the fiscal year end of the year-t report, from SEC's filing list
        for f in (meta.get(cik) or {}).get("annual", []):
            if f["period"][:4] == str(t) and not f["form"].endswith("/A"):
                return int(f["period"][5:7])
        return None

    funnel, elig = {"AAER companies": len(first)}, []
    for cik, t in first.items():
        cik, t = int(cik), int(t)
        if cik not in years.index or not window(t) <= years[cik]:
            continue
        funnel["all five reports T-4..T in corpus"] = funnel.get("all five reports T-4..T in corpus", 0) + 1
        m = fye_month(cik, t)
        if m is None or m < 6:   # fiscal years ending Jan-May: the list's year convention is ambiguous, skip
            continue
        funnel["fiscal year ends June-December"] = funnel.get("fiscal year ends June-December", 0) + 1
        if sum(chars[(cik, y)] for y in window(t)) > MAX_TOTAL or sic2(meta, cik) is None:
            continue
        funnel["five reports fit in one prompt, industry code known"] = funnel.get(
            "five reports fit in one prompt, industry code known", 0) + 1
        elig.append((cik, t))
    elig.sort()
    picked = rng.sample(elig, N_FRAUD)
    funnel["picked for the pilot (random, fixed seed)"] = len(picked)

    used, rows = set(c for c, _ in picked), []
    for cik, t in picked:
        target = chars[(cik, t)]
        pool = [c for c in years.index if c not in listed and c not in used and window(t) <= years[c]
                and sum(chars[(c, y)] for y in window(t)) <= MAX_TOTAL]
        pool.sort(key=lambda c: abs(np.log(chars[(c, t)] / target)))
        same, k = [], 0
        while len(same) < 1 + N_PEERS and k < len(pool):   # look up industry codes outward from the closest in length
            batch = pool[k:k + 150]
            k += 150
            meta = secmeta.get(batch)
            same += [c for c in batch if sic2(meta, c) == sic2(meta, cik)]
        control, peers = same[0], same[1:1 + N_PEERS]
        used.update([control] + peers)
        for label, c in ((1, cik), (0, control)):
            rows.append({"cik": c, "label": label, "t": t, "sic2": sic2(meta, cik), "pair_fraud_cik": cik,
                         "chars_t": int(chars[(c, t)]), "chars_5y": int(sum(chars[(c, y)] for y in window(t))),
                         "peers": " ".join(map(str, peers)), "pool_searched": k})
    df = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    df.insert(0, "id", [f"c{i + 1:03d}" for i in range(len(df))])
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(f"{ROOT}/pilot", exist_ok=True)
    df.to_csv(KEY, index=False)
    df[["id", "label", "t", "sic2", "chars_t", "chars_5y"]].to_csv(f"{OUT}/cases.csv", index=False)
    pd.Series(funnel).to_csv(f"{OUT}/selection_funnel.csv", header=["companies"])
    pd.DataFrame(elig, columns=["cik", "t"]).to_csv(f"{ROOT}/pilot/eligible_fraud.csv", index=False)
    print(pd.Series(funnel).to_string())
    print(df.groupby("label")[["chars_t", "chars_5y", "t"]].median().to_string())
    print("first misstated year of picked:", sorted(t for _, t in picked))


def text_of(row):
    req = urllib.request.Request(f"{BASE}/{row.dir_year}/{row.split}.jsonl", headers={
        **UA, "Range": f"bytes={row.offset}-{row.offset + row.nbytes - 1}"})
    d = json.loads(urllib.request.urlopen(req, timeout=300).read())
    assert int(d["cik"]) == row.cik and int(d["year"]) == row.year
    parts = [f"ANNUAL REPORT (FORM 10-K) FOR THE FISCAL YEAR ENDING IN {row.year}"]
    for k, title in ITEMS.items():
        body = (d.get(f"section_{k}") or "").strip()
        if body:
            parts.append(f"===== ITEM {k}. {title.upper()} =====\n{body}")
    return "\n\n".join(parts)


def texts():
    idx = index().set_index(["cik", "year"])
    key = pd.read_csv(KEY)
    for r in key.itertuples():
        d = f"{ROOT}/pilot/cases/{r.id}"
        os.makedirs(f"{d}/peers", exist_ok=True)
        want = [(r.cik, y, f"{d}/FY{y}.txt") for y in range(r.t - YEARS + 1, r.t + 1)]
        for j, p in enumerate(str(r.peers).split(), 1):
            want += [(int(p), y, f"{d}/peers/peer{j}_FY{y}.txt") for y in (r.t - 1, r.t)]
        for cik, y, path in want:
            if not os.path.exists(path):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text_of(types.SimpleNamespace(**idx.loc[(cik, y)].to_dict(), cik=cik, year=y)))
        print(r.id, flush=True)


if __name__ == "__main__":
    {"select": select, "texts": texts}[sys.argv[1]]()
