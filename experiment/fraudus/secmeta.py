"""Filing dates, report periods and industry codes from the SEC submissions API for a list of companies.

  python -m experiment.fraudus.secmeta <file with one CIK per line> -> data/fraudus/secmeta.jsonl (appends)
"""
import concurrent.futures as cf
import json
import os
import sys

from ..restatement.sec_events import fetch

PATH = "data/fraudus/secmeta.jsonl"
ANNUAL = ("10-K", "10-K405", "10-KSB", "10-KSB40", "10-KT", "10-K/A", "10-K405/A", "10-KSB/A", "10-KT/A", "10-KSB40/A")


def rows(block):
    for form, date, period, acc in zip(block["form"], block["filingDate"], block["reportDate"],
                                       block["accessionNumber"]):
        if form in ANNUAL:
            yield {"form": form, "date": date, "period": period, "acc": acc}


def one(cik):
    j = fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if j is None:
        return {"cik": cik, "missing": True}
    out = list(rows(j["filings"]["recent"]))
    for f in j["filings"].get("files", []):
        older = fetch(f"https://data.sec.gov/submissions/{f['name']}")
        if older:
            out.extend(rows(older))
    return {"cik": cik, "name": j["name"], "sic": j.get("sic"), "sic_desc": j.get("sicDescription"),
            "former": [n["name"] for n in j.get("formerNames", [])], "annual": out}


def load():
    out = {}
    if os.path.exists(PATH):
        for line in open(PATH):
            r = json.loads(line)
            out[r["cik"]] = r
    return out


def get(ciks, workers=10):
    have = load()
    todo = [c for c in ciks if c not in have]
    with open(PATH, "a") as fh, cf.ThreadPoolExecutor(workers) as ex:
        for rec in ex.map(one, todo):
            fh.write(json.dumps(rec) + "\n")
            have[rec["cik"]] = rec
    return have


if __name__ == "__main__":
    ciks = [int(x) for x in open(sys.argv[1]).read().split()]
    m = get(ciks)
    print("companies:", len(ciks), "missing at SEC:", sum(bool(m[c].get("missing")) for c in ciks))
