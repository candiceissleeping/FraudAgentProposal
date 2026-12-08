"""Pick the first-round staff comment letters on Form 10-K filings out of the collected letters.

Usage: python build_index.py <data_dir> <index.csv>
Reads <data_dir>/letters.jsonl (from find_letters.py). Writes <data_dir>/first_round.json (with letter text, for
build_cases.py) and <index.csv> (one line per letter, without the text).
A letter is kept when its subject line names a Form 10-K, it opens a review rather than replying to the company's
response or closing the review, and it has at least one numbered comment.
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comments import count_comments  # noqa: E402


def main(data_dir, index_csv):
    first, seen = [], set()
    for line in open(os.path.join(data_dir, "letters.jsonl")):
        x = json.loads(line)
        m = re.search(r"(?s)\bRe:\s*(.*?)\n\s*Dear\b[^\n]*\n(.*)", x["text"])
        if not m or x["accession"] in seen:
            continue
        subject, opening = " ".join(m.group(1).split()), " ".join(m.group(2).split())[:200]
        if "10-K" not in subject or re.search(r"completed our review", x["text"], re.I):
            continue
        if (re.search(r"\bresponse", subject, re.I) or re.search(r"\bresponses?\b|\bletter dated\b", opening, re.I)
                or re.search(r"response\s+to\s+(?:prior\s+|our\s+)?comment", x["text"], re.I)):
            continue  # a later round of the same review
        ncom = count_comments(x["text"])
        if ncom == 0:
            continue
        seen.add(x["accession"])
        first.append({"symbol": x["symbol"], "cik": x["cik"], "company": x["company"], "sic": x["sic"], "date": x["date"],
                      "accession": x["accession"], "ncom": ncom, "re": " ".join(x["text"][m.start(1):].split())[:200],
                      "other_forms": int(bool(re.search(r"10-Q|8-K", subject))), "text": x["text"]})
    first.sort(key=lambda x: (x["date"], x["symbol"]))
    json.dump(first, open(os.path.join(data_dir, "first_round.json"), "w"))
    with open(index_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "company", "industry", "letter_date", "accession", "numbered_comments", "also_names_10q_or_8k", "subject"])
        for x in first:
            w.writerow([x["symbol"], x["company"], x["sic"], x["date"], x["accession"], x["ncom"], x["other_forms"], x["re"][:160]])
    print("first-round letters:", len(first), "companies:", len({x["symbol"] for x in first}), "comments:", sum(x["ncom"] for x in first))


if __name__ == "__main__":
    main(*sys.argv[1:])
