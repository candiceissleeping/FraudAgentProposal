"""Build test cases for predicting SEC staff comments on a Form 10-K.

Usage: python build_cases.py <data_dir> <n_cases> [seed]
Reads <data_dir>/first_round.json and letters.jsonl (from find_letters.py).
For each chosen letter, downloads the 10-K it reviews and the earnings press release that preceded it, and
writes <data_dir>/cases/<SYMBOL>/{case.json, tenk.txt, press_release.txt, comments.txt}.
"""
import datetime as dt
import html
import json
import os
import random
import re
import sys
import time
import urllib.request

UA = os.environ.get("SEC_UA") or "academic-research " + os.environ["SEC_CONTACT"]
FINANCIAL = re.compile(r"insurance|bank|credit|finance|broker|trust", re.I)


def get(url):
    time.sleep(0.25)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def to_text(doc):
    doc = re.sub(r"(?is)<ix:header>.*?</ix:header>", " ", doc)
    doc = re.sub(r"(?is)<(script|style).*?</\1>", " ", doc)
    doc = re.sub(r"(?i)</t[dh]>", " | ", doc)
    doc = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</div>", "\n", doc)
    doc = html.unescape(re.sub(r"<[^>]+>", " ", doc)).replace("\xa0", " ")
    doc = re.sub(r"[ \t]+", " ", doc)
    doc = re.sub(r"(\|\s*)+\|", "|", doc)
    return re.sub(r"\n\s*\n+", "\n", doc).strip()


def comment_section(text):
    """The part of the letter from the first numbered comment to the closing boilerplate."""
    m = re.search(r"(?m)^\s*1\.\s+\S", text)
    start = text.rfind("\n", 0, text.rfind("\n", 0, m.start())) if m else 0
    end = re.search(r"(?i)we remind you|in closing|please contact|you may contact", text[m.start() if m else 0:])
    body = text[max(start, 0): (m.start() + end.start()) if (m and end) else len(text)]
    return re.sub(r"\n\s*\n+", "\n", body).strip()


def main(data_dir, n_cases, seed="20261208"):
    first = json.load(open(os.path.join(data_dir, "first_round.json")))
    pool = [x for x in first if x["date"] >= "2025-01-01" and 2 <= x["ncom"] <= 5
            and not re.search("10-Q|8-K", x["re"]) and not FINANCIAL.search(x["sic"] or "")]
    pool.sort(key=lambda x: (x["date"], x["symbol"]))
    random.Random(int(seed)).shuffle(pool)
    print("eligible letters:", len(pool))
    done = 0
    for x in pool:
        if done >= int(n_cases):
            break
        try:
            r = json.loads(get(f"https://data.sec.gov/submissions/CIK{x['cik']:010d}.json"))["filings"]["recent"]
            rows = list(zip(r["form"], r["filingDate"], r["accessionNumber"], r["primaryDocument"], r["items"]))
            tenk = next((row for row in rows if row[0] == "10-K" and row[1] < x["date"]), None)  # most recent 10-K before the letter
            if tenk is None:
                continue
            base = f"https://www.sec.gov/Archives/edgar/data/{x['cik']}/"
            tenk_text = to_text(get(base + tenk[2].replace("-", "") + "/" + tenk[3]).decode("utf-8", "ignore"))
            press = None
            for form, fdate, acc, _, items in rows:  # newest first
                gap = (dt.date.fromisoformat(tenk[1]) - dt.date.fromisoformat(fdate)).days
                if form == "8-K" and "2.02" in items and 0 <= gap <= 60:
                    raw = get(base + acc.replace("-", "") + f"/{acc}.txt").decode("utf-8", "ignore")
                    for typ, body in re.findall(r"<DOCUMENT>\s*<TYPE>([^\n]+)\n(.*?)</DOCUMENT>", raw, re.S):
                        if typ.strip().upper() in ("EX-99.1", "EX-99", "EX-99.01"):
                            m = re.search(r"<TEXT>(.*)</TEXT>", body, re.S)
                            press = {"filed": fdate, "text": to_text(m.group(1) if m else body)}
                            break
                    if press:
                        break
        except Exception as e:  # download failure: skip this letter
            print("error", x["symbol"], repr(e)[:120])
            continue
        d = os.path.join(data_dir, "cases", x["symbol"])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "tenk.txt"), "w").write(tenk_text)
        open(os.path.join(d, "press_release.txt"), "w").write(press["text"] if press else "")
        open(os.path.join(d, "comments.txt"), "w").write(comment_section(x["text"]))
        case = {"symbol": x["symbol"], "company": x["company"], "industry": x["sic"], "cik": x["cik"],
                "letter_date": x["date"], "letter_accession": x["accession"], "n_comments": x["ncom"], "subject": x["re"][:200],
                "tenk_filed": tenk[1], "tenk_accession": tenk[2], "tenk_words": len(tenk_text.split()),
                "press_filed": press["filed"] if press else None, "press_words": len(press["text"].split()) if press else 0}
        json.dump(case, open(os.path.join(d, "case.json"), "w"), indent=1)
        done += 1
        print(done, x["symbol"], "letter", x["date"], "comments", x["ncom"], "| 10-K filed", tenk[1], "words", case["tenk_words"],
              "| press", case["press_filed"], case["press_words"])


if __name__ == "__main__":
    main(*sys.argv[1:])
