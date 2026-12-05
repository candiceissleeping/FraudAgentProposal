"""Link the FinLongDocQA report files to SEC structured data (XBRL) without a ticker list.

data.sec.gov answers a plain client name; www.sec.gov (which holds the ticker->CIK list) asks for a contact e-mail,
which we do not send. So each company folder is linked to its SEC identifier (CIK) through its numbers: the
"Total assets" figures printed in its reports are looked up in SEC's all-filers table of total assets
(the XBRL `frames` API). A folder is linked only if at least two different year-end values point to the same CIK.

  python -m experiment.crossdoc.sec link      -> data/crossdoc/links.csv
  python -m experiment.crossdoc.sec facts     -> data/crossdoc/facts/CIK*.json for the linked companies
"""
import collections
import glob
import json
import os
import re
import sys
import time
import urllib.request

import pandas as pd

REPORTS = "data/finlongdocqa/reports"
DATA = "data/crossdoc"
UA = {"User-Agent": "academic-research-script/1.0"}
NUM = re.compile(r"\(?\$?\s?\d{1,3}(?:,\d{3})+(?:\.\d+)?\)?|\d+\.\d+")


def get(url, path):
    if not os.path.exists(path):
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                    body = r.read()
                with open(path, "wb") as fh:
                    fh.write(body)
                time.sleep(0.15)
                break
            except Exception as ex:  # 404 for an empty frame, or a transient error
                if "404" in repr(ex):
                    return None
                time.sleep(2 * (attempt + 1))
        else:
            return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def assets_index():
    idx = collections.defaultdict(set)
    for y in (2022, 2023, 2024, 2025):
        for q in (1, 2, 3, 4):
            if y == 2025 and q > 1:
                continue
            j = get(f"https://data.sec.gov/api/xbrl/frames/us-gaap/Assets/USD/CY{y}Q{q}I.json",
                    f"{DATA}/frames/Assets_CY{y}Q{q}I.json")
            for d in (j or {}).get("data", []):
                idx[int(d["val"])].add((d["cik"], d["entityName"]))
    return idx


def numbers(line):
    out = []
    for tok in NUM.findall(line):
        try:
            out.append(float(tok.replace(",", "").replace("$", "").strip("() ")))
        except ValueError:
            pass
    return out


def link():
    idx = assets_index()
    rows = []
    for d in sorted(glob.glob(f"{REPORTS}/*")):
        tick, votes = os.path.basename(d), collections.Counter()
        names = {}
        for f in glob.glob(f"{d}/*.md"):
            seen = set()
            for line in open(f, encoding="utf-8"):
                if re.search(r"total assets", line, re.I):
                    for n in numbers(line):
                        for scale in (1e6, 1e3, 1):
                            v = int(round(n * scale))
                            if v >= 5e7 and v in idx and len(idx[v]) == 1:
                                (cik, name), = idx[v]
                                if (cik, v) not in seen:
                                    seen.add((cik, v))
                                    votes[cik] += 1
                                    names[cik] = name
        if votes:
            (cik, n), = votes.most_common(1)
            second = votes.most_common(2)[1][1] if len(votes) > 1 else 0
            rows.append({"ticker": tick, "cik": cik, "sec_name": names[cik], "matching_values": n,
                         "runner_up_values": second})
        else:
            rows.append({"ticker": tick, "cik": None, "sec_name": None, "matching_values": 0, "runner_up_values": 0})
    df = pd.DataFrame(rows)
    df["linked"] = (df.matching_values >= 2) & (df.runner_up_values * 2 <= df.matching_values)
    df.to_csv(f"{DATA}/links.csv", index=False)
    return df


def facts(limit=None):
    df = pd.read_csv(f"{DATA}/links.csv")
    df = df[df.linked].head(limit)
    n = 0
    for cik in df.cik.astype(int):
        j = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json", f"{DATA}/facts/CIK{cik:010d}.json")
        n += j is not None
    return n, len(df)


if __name__ == "__main__":
    if sys.argv[1] == "link":
        df = link()
        print(df.linked.sum(), "of", len(df), "folders linked")
        print(df[df.linked].sample(12, random_state=1).to_string(index=False))
        print(df[~df.linked].head(8).to_string(index=False))
    else:
        print(facts(int(sys.argv[2]) if len(sys.argv) > 2 else None))
