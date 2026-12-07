"""Pick target calls and download each one's earnings press release (8-K Item 2.02, EX-99.1) from SEC EDGAR.

Usage: python select_fetch.py <data_dir> <n_targets> [seed]
Reads <data_dir>/calls.jsonl; writes <data_dir>/targets.json and <data_dir>/press/<SYMBOL>.txt.
The SEC requires a declared contact in the User-Agent: set SEC_CONTACT (or SEC_UA) in the environment.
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
MIN_TARGET_DATE = "2024-07-01"
MIN_ANALYSTS = 6


def get(url):
    time.sleep(0.25)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def prev_label(y, q):
    return (y, q - 1) if q > 1 else (y - 1, 4)


def to_text(doc):
    doc = re.sub(r"(?is)<(script|style).*?</\1>", " ", doc)
    doc = re.sub(r"(?i)</t[dh]>", " | ", doc)
    doc = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</div>", "\n", doc)
    doc = html.unescape(re.sub(r"<[^>]+>", " ", doc)).replace("\xa0", " ")
    doc = re.sub(r"[ \t]+", " ", doc)
    doc = re.sub(r"(\|\s*)+\|", "|", doc)
    return re.sub(r"\n\s*\n+", "\n", doc).strip()


def press_release(cik, call_date):
    sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))["filings"]["recent"]
    d0 = dt.date.fromisoformat(call_date)
    for form, fdate, acc, items in zip(sub["form"], sub["filingDate"], sub["accessionNumber"], sub["items"]):
        gap = (d0 - dt.date.fromisoformat(fdate)).days
        if form == "8-K" and "2.02" in items and 0 <= gap <= 2:
            raw = get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt").decode("utf-8", "ignore")
            docs = re.findall(r"<DOCUMENT>\s*<TYPE>([^\n]+)\n(.*?)</DOCUMENT>", raw, re.S)
            for typ, body in docs:
                if typ.strip().upper() in ("EX-99.1", "EX-99", "EX-99.01"):
                    m = re.search(r"<TEXT>(.*)</TEXT>", body, re.S)
                    text = to_text(m.group(1) if m else body)
                    if len(text.split()) > 300:
                        return {"accession": acc, "filed": fdate, "text": text}
    return None


def main(data_dir, n_targets, seed="20261207"):
    calls = {}
    for line in open(os.path.join(data_dir, "calls.jsonl")):
        c = json.loads(line)
        calls[(c["symbol"], c["year"], c["quarter"])] = {k: c[k] for k in ("date", "company")} | {"n": sum(len(a["first_question"].split()) >= 15 for a in c["analysts"])}
    by_symbol = {}
    for (s, y, q), c in calls.items():
        if c["date"] < MIN_TARGET_DATE or c["n"] < MIN_ANALYSTS:
            continue
        chain, key, ok = [], (y, q), True
        for _ in range(4):
            key = prev_label(*key)
            p = calls.get((s, *key))
            last = chain[-1]["date"] if chain else c["date"]
            if p is None or not (60 <= (dt.date.fromisoformat(last) - dt.date.fromisoformat(p["date"])).days <= 130):
                ok = False
                break
            chain.append({"year": key[0], "quarter": key[1], "date": p["date"]})
        if ok:
            by_symbol.setdefault(s, []).append({"symbol": s, "year": y, "quarter": q, "date": c["date"], "company": c["company"], "prior": chain})
    print("eligible symbols:", len(by_symbol), "eligible calls:", sum(map(len, by_symbol.values())))
    tick = {v["ticker"]: int(v["cik_str"]) for v in json.loads(get("https://www.sec.gov/files/company_tickers.json")).values()}
    rng = random.Random(int(seed))
    symbols = sorted(by_symbol)
    rng.shuffle(symbols)
    os.makedirs(os.path.join(data_dir, "press"), exist_ok=True)
    targets, skipped = [], []
    for s in symbols:
        if len(targets) >= int(n_targets):
            break
        t = rng.choice(sorted(by_symbol[s], key=lambda x: x["date"]))
        cik = tick.get(s) or tick.get(s.replace(".", "-"))
        try:
            pr = press_release(cik, t["date"]) if cik else None
        except Exception as e:  # network or parsing failure: skip this company
            pr = None
            print("error", s, repr(e)[:100])
        if pr is None:
            skipped.append(s)
            continue
        open(os.path.join(data_dir, "press", s + ".txt"), "w").write(pr["text"])
        t.update(cik=cik, press_accession=pr["accession"], press_filed=pr["filed"], press_words=len(pr["text"].split()))
        targets.append(t)
        print(len(targets), s, t["date"], "press words", t["press_words"])
    json.dump({"seed": seed, "targets": targets, "skipped_no_press_release": skipped}, open(os.path.join(data_dir, "targets.json"), "w"), indent=1)
    print("skipped (no press release found):", skipped)


if __name__ == "__main__":
    main(*sys.argv[1:])
