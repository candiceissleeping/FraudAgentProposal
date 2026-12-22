"""Section 42 (pilot_design.md): pick fraud firms from the Bao et al. (2020) AAER list and match one control each.

Program only, no model calls.

  python3 -m experiment.audit_v5.bao_select order            # -> results/audit_v5/bao_order.csv (fixed shuffle)
  python3 -m experiment.audit_v5.bao_select pick <n>         # walk the order, -> results/audit_v5/bao_pairs.csv

Population: firms whose first misstated year (YEARA) is 2003-2008, minus every CIK already used in data/audit_v5.
Fraud firm passes if EDGAR has: an original 10-K for a fiscal year ending June-December of year t (t = first
misstated year), at least one fiscal-t 10-Q filed before that 10-K, and a fiscal-(t-1) 10-K.
Control: same current 4-digit SIC on EDGAR, never on the AAER list, the same filings, total assets (program reads
"Total assets" from the 10-K text) within 3x of the fraud firm, nearest on log ratio. At most 60 candidates per SIC
(seeded sample) are sized.
"""
import csv
import glob
import json
import math
import os
import random
import re
import sys

from experiment.audit_v4 import external as ex

LIST_URL = "https://raw.githubusercontent.com/JarFraud/FraudDetection/master/AAER_firm_year.csv"
LIST = "data/audit_v5/labels/AAER_firm_year.csv"
ORDER = "results/audit_v5/bao_order.csv"
PAIRS = "results/audit_v5/bao_pairs.csv"
SEED = 20261222
RAW = "data/audit_v5/raw"
ex.RAW = RAW


def aaer():
    if not os.path.exists(LIST):
        os.makedirs(os.path.dirname(LIST), exist_ok=True)
        open(LIST, "wb").write(ex.get(LIST_URL))
    rows = list(csv.DictReader(open(LIST)))
    first = {}
    for r in rows:
        c, y = int(r["CIK"]), int(r["YEARA"])
        first[c] = min(first.get(c, y), y)
    return first


def used_ciks():
    out = set()
    for f in glob.glob("data/audit_v5/*/external/case.json"):
        try:
            out.add(int(json.load(open(f))["cik"]))
        except Exception:
            pass
    return out


def order():
    first = aaer()
    used = used_ciks()
    pop = sorted(c for c, y in first.items() if 2003 <= y <= 2008 and c not in used)
    random.Random(SEED).shuffle(pop)
    with open(ORDER, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "cik", "t"])
        for i, c in enumerate(pop, 1):
            w.writerow([i, c, first[c]])
    print("population", len(pop), "excluded as used", sum(1 for c, y in first.items() if 2003 <= y <= 2008) - len(pop))


def filings_ok(cik, t):
    """(ok, reason, 10-K row, info)"""
    try:
        info, subs = ex.submissions(cik)
    except Exception as e:
        return False, f"submissions error {e}", None, None
    ks = [r for r in subs if r["form"] in ex.ANNUAL and r["period"][:4] == str(t)]
    if not ks:
        return False, "no fiscal-t 10-K", None, info
    k = min(ks, key=lambda r: r["filed"])
    if not ("06" <= k["period"][5:7] <= "12"):
        return False, f"fiscal year ends {k['period']}", None, info
    T = k["filed"]
    end = k["period"]
    start = f"{t - 1}{end[4:]}"
    qs = [r for r in subs if r["form"].startswith("10-Q") and start < r["period"] < end and r["filed"] <= T]
    if not qs:
        return False, "no fiscal-t 10-Q before T", None, info
    prior = [r for r in subs if r["form"] in ex.ANNUAL and r["period"][:4] == str(t - 1) and r["filed"] <= T]
    if not prior:
        return False, "no fiscal t-1 10-K", None, info
    return True, "", k, info


NUM = re.compile(r"\(?\$?\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+(?:\.[0-9]+)?)")


UNIT = [(1e6, r"in millions|millions of (?:u\.s\. )?dollars|\$ ?millions|\(millions"),
        (1e3, r"in thousands|thousands of (?:u\.s\. )?dollars|\(0{3}|0{3}'?s omitted|\$ ?0{3}\b|\(thousands|in 0{3}s")]


def unit_before(text, pos):
    best = (None, -1)
    head = text[max(0, pos - 3000):pos].lower()
    for mult, pat in UNIT:
        for m in re.finditer(pat, head):
            if m.start() > best[1]:
                best = (mult, m.start())
    return best[0]


def total_assets(cik, k):
    """Program read of total assets (USD) from the 10-K main document and EX-13; None if not found.
    Prefers the balance-sheet line (followed by the liabilities section); unit from the nearest unit phrase before it."""
    try:
        docs = ex.filing_docs(cik, k["acc"])
    except Exception:
        return None
    texts = [ex.to_text(d["body"], d["filename"]) for d in docs
             if d["type"] in ex.ANNUAL or d["type"].startswith("EX-13")]
    hits = []
    for text in texts:
        for m in re.finditer(r"(?i)total\s+assets(?!\s+acquired)[\s.:$]*", text):
            tail = text[m.end():m.end() + 120]
            nm = NUM.match(re.sub(r"^[\s|$]+", "", tail))
            if not nm:
                continue
            raw = nm.group(1)
            v = float(raw.replace(",", ""))
            if v < 100:
                continue
            bs = bool(re.search(r"(?i)liabilities\s+and\s+[^|\n]{0,40}?(?:equity|capital|deficit|surplus)",
                               text[m.end():m.end() + 400]))
            unit = unit_before(text, m.start())
            if unit is None:
                unit = 1e6 if re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})*\.[0-9]", raw) else (1.0 if v >= 1e6 else 1e3)
            hits.append((bs, len(hits), v * unit))
    if not hits:
        return None
    bs_hits = [h for h in hits if h[0]]
    if bs_hits:
        return bs_hits[0][2]                       # first balance-sheet line (consolidated comes first)
    return max(h[2] for h in hits)                 # else the largest (parent-only schedules are smaller)


def sic_companies(sic):
    out, start = [], 0
    while True:
        url = (f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic}&type=10-K&dateb=&owner=include"
               f"&count=100&start={start}&output=atom")
        h = ex.get(url, f"{RAW}/sic_{sic}_{start}.xml").decode("latin-1")
        ciks = [int(c) for c in re.findall(r"<cik>(\d+)</cik>", h)]
        out += ciks
        if len(ciks) < 100:
            break
        start += 100
    return out


def pick(n, after=0, first_case=1, ctrl_offset=10, out=PAIRS):
    """walk the order after rank `after`; fraud cases b{first_case}.., controls + ctrl_offset (section 43)"""
    first = aaer()
    used = set()
    if after:   # controls already used in earlier pairs are not reused
        used = {int(r["control_cik"]) for r in csv.DictReader(open(PAIRS))} | {1132651}
    order_rows = [r for r in csv.DictReader(open(ORDER)) if int(r["rank"]) > after]
    log = []
    pairs = []
    for r in order_rows:
        if len(pairs) >= n:
            break
        cik, t = int(r["cik"]), int(r["t"])
        ok, why, k, info = filings_ok(cik, t)
        if not ok:
            log.append((r["rank"], cik, t, "fraud", why)); print(r["rank"], cik, "skip:", why, flush=True); continue
        ta = total_assets(cik, k)
        if not ta:
            log.append((r["rank"], cik, t, "fraud", "total assets not read")); print(r["rank"], cik, "skip: TA", flush=True)
            continue
        sic = info.get("sic")
        cands = [c for c in sic_companies(sic) if c != cik and c not in first and c not in used]
        if len(cands) > 60:
            cands = random.Random(SEED + cik).sample(sorted(cands), 60)
        best = None
        near = []
        for c in cands:
            ok2, _, k2, info2 = filings_ok(c, t)
            if not ok2:
                continue
            ta2 = total_assets(c, k2)
            if not ta2:
                continue
            d = abs(math.log(ta2 / ta))
            if d <= math.log(3):
                near.append((round(d, 4), c, info2["name"], round(ta2)))
            if d <= math.log(3) and (best is None or d < best[0]):
                best = (d, c, info2["name"], ta2, k2["filed"])
        if not best:
            log.append((r["rank"], cik, t, "control", f"no SIC {sic} control within 3x ({len(cands)} candidates)"))
            print(r["rank"], cik, "skip: no control", sic, len(cands), flush=True)
            continue
        i = len(pairs) + first_case
        used.add(best[1])
        pairs.append({"fraud_case": f"b{i:02d}", "control_case": f"b{i + ctrl_offset:02d}", "rank": r["rank"],
                      "fraud_cik": cik, "fraud_name": info["name"], "t": t, "sic": sic, "fraud_T": k["filed"],
                      "fraud_ta": round(ta), "control_cik": best[1], "control_name": best[2],
                      "control_ta": round(best[3]), "control_T": best[4], "ratio": round(math.exp(best[0]), 2),
                      "n_candidates": len(cands),
                      "next_controls": ";".join(f"{c}:{nm}:{t2}" for _, c, nm, t2 in sorted(near)[1:4])})
        print("PAIR", pairs[-1], flush=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pairs[0].keys()))
        w.writeheader()
        w.writerows(pairs)
    with open(out.replace(".csv", "_skipped.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "cik", "t", "side", "reason"])
        w.writerows(log)


if __name__ == "__main__":
    if sys.argv[1] == "order":
        order()
    elif len(sys.argv) > 3:   # pick <n> <after_rank> <first_case> <ctrl_offset> <out>
        pick(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
    else:
        pick(int(sys.argv[2]))
