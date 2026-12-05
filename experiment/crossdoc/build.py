"""Generate cross-document questions whose answer key comes from SEC structured data, not from a language model.

  python -m experiment.crossdoc.build      -> results/crossdoc/pilot/questions.jsonl (+ a printed summary)

Every figure in an answer key is (a) the value the company itself filed in XBRL for that 10-K and (b) checked to be
printed in the report file the question points to. A company-year whose figures fail check (b) is not used.

Two question families, both needing far more text than one prompt holds:
  peer     8 companies, one fiscal year (8 reports): which company has the highest <balance-sheet item> / total
           assets, and what is that ratio?
  restate  6 companies, fiscal 2022 and 2023 reports (12 reports): for which companies does the fiscal-2022 figure
           printed in the 2023 report differ from the one originally printed in the 2022 report, and by how much?
           Differences that are only rounding (thousands one year, millions the next) do not count.

History: the first version counted any numeric difference and also asked about "operating income". The pilot showed
that (i) a third of the "differences" were rounding only and (ii) the XBRL operating-income tag is often not a line
on the income statement. Both were changed before the results reported; the first version's questions and
predictions are kept in results/crossdoc/pilot/restate_v1_rounding_counted/.
"""
import collections
import datetime as dt
import json
import os
import random
import re

import pandas as pd

from ..finlongdocqa import pilot as fl
from . import sec

OUT = "results/crossdoc/pilot"
SEED = 20261206
K_PEER, K_RESTATE = 8, 6
N_PEER, N_RESTATE = 40, 30

PEER_ITEMS = {  # tag -> wording used in the question
    "Goodwill": "goodwill",
    "CashAndCashEquivalentsAtCarryingValue": "cash and cash equivalents",
    "StockholdersEquity": "total stockholders' (shareholders') equity attributable to the company, excluding "
                          "noncontrolling interests",
    "InventoryNet": "inventories",
    "PropertyPlantAndEquipmentNet": "property, plant and equipment, net",
    "AccountsReceivableNetCurrent": "accounts receivable, net (current)",
    "RetainedEarningsAccumulatedDeficit": "retained earnings (or accumulated deficit)",
}
RESTATE_ITEMS = {  # name -> (candidate tags, wording, is a flow over the year)
    "revenue": (["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                 "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"],
                "total revenues (net sales) for fiscal 2022", True),
    "net income": (["NetIncomeLoss"], "net income (loss) attributable to the company for fiscal 2022", True),
    "total assets": (["Assets"], "total assets at the end of fiscal 2022", False),
}
_TOK = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")


def doc_numbers(ticker, year):
    with open(f"{sec.REPORTS}/{ticker}/{year}.md", encoding="utf-8") as fh:
        return {t.replace(",", "") for t in _TOK.findall(fh.read())}


def printed(val, nums):
    """Is the filed value printed in the report, in dollars, thousands or millions?"""
    for scale in (1e6, 1e3, 1):
        x = abs(val) / scale
        for d in (0, 1, 2, 3):
            s = f"{x:.{d}f}"
            if abs(float(s) - x) < 1e-9 and len(s.replace(".", "").lstrip("0")) >= 3 and s in nums:
                return True
    return False


def unit(v):
    """The precision a filed value is stated in: 10 ** (its trailing zeros), at most one million."""
    v, u = abs(int(v)), 1
    while v and v % 10 == 0 and u < 1_000_000:
        v, u = v // 10, u * 10
    return u


def really_differs(o, l):
    """Two filed values differ beyond rounding. A company that moves from thousands to millions prints
    8,178,559 one year and 8,179 the next; that is not a restatement."""
    return abs(l - o) > 0.5 * max(unit(o), unit(l))


def days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


class Company:
    def __init__(self, ticker, cik):
        self.ticker, self.cik = ticker, int(cik)
        with open(f"{sec.DATA}/facts/CIK{self.cik:010d}.json", encoding="utf-8") as fh:
            self.gaap = json.load(fh)["facts"].get("us-gaap", {})
        self.fy_end = {}  # accession of a 10-K -> its fiscal year-end
        for e in self.entries("Assets"):
            if e["form"] == "10-K":
                self.fy_end[e["accn"]] = max(self.fy_end.get(e["accn"], ""), e["end"])
        self.nums, self.accn = {}, {}

    def entries(self, tag):
        return self.gaap.get(tag, {}).get("units", {}).get("USD", [])

    def instant(self, tag, accn, end):
        v = {e["val"] for e in self.entries(tag) if e["accn"] == accn and e["end"] == end and "start" not in e}
        return v.pop() if len(v) == 1 else None

    def flow(self, tag, accn, end):
        v = {(e["start"], e["val"]) for e in self.entries(tag)
             if e["accn"] == accn and e["end"] == end and "start" in e and 340 <= days(e["start"], e["end"]) <= 380}
        return v.pop() if len(v) == 1 else None

    def numbers(self, year):
        if year not in self.nums:
            self.nums[year] = doc_numbers(self.ticker, year)
        return self.nums[year]

    def filing(self, year):
        """The 10-K behind reports/<ticker>/<year>.md: its year-end total assets AND the prior year-end total
        assets must both be printed in the file."""
        if year in self.accn:
            return self.accn[year]
        best = None
        if os.path.exists(f"{sec.REPORTS}/{self.ticker}/{year}.md"):
            for accn, end in self.fy_end.items():
                if abs(int(end[:4]) - int(year)) > 1:
                    continue
                cur = self.instant("Assets", accn, end)
                prior_ends = sorted({e["end"] for e in self.entries("Assets") if e["accn"] == accn and e["end"] < end})
                prior = self.instant("Assets", accn, prior_ends[-1]) if prior_ends else None
                if cur and prior and printed(cur, self.numbers(year)) and printed(prior, self.numbers(year)):
                    if best is None or abs(int(end[:4]) - int(year)) < abs(int(best[1][:4]) - int(year)):
                        best = (accn, end)
        self.accn[year] = best
        return best


def companies():
    links = pd.read_csv(f"{sec.DATA}/links.csv")
    out = []
    for r in links[links.linked].itertuples():
        if os.path.exists(f"{sec.DATA}/facts/CIK{int(r.cik):010d}.json"):
            out.append(Company(r.ticker, r.cik))
    return out


def peer_values(cos):
    rows = []
    for c in cos:
        for year in ("2022", "2023", "2024"):
            f = c.filing(year)
            if not f:
                continue
            accn, end = f
            assets = c.instant("Assets", accn, end)
            for tag in PEER_ITEMS:
                v = c.instant(tag, accn, end)
                if v and v > 0 and printed(v, c.numbers(year)):
                    rows.append({"ticker": c.ticker, "year": year, "tag": tag, "value": v, "assets": assets,
                                 "ratio": round(100 * v / assets, 2), "accn": accn, "fy_end": end})
    return pd.DataFrame(rows)


def restate_values(cos):
    rows = []
    for c in cos:
        f22, f23 = c.filing("2022"), c.filing("2023")
        if not (f22 and f23) or f22[0] == f23[0]:
            continue
        (a22, end22), (a23, _) = f22, f23
        for name, (tags, _, is_flow) in RESTATE_ITEMS.items():
            for tag in tags:
                if is_flow:
                    o, l = c.flow(tag, a22, end22), c.flow(tag, a23, end22)
                    if not (o and l) or o[0] != l[0]:
                        continue
                    o, l = o[1], l[1]
                else:
                    o, l = c.instant(tag, a22, end22), c.instant(tag, a23, end22)
                    if o is None or l is None:
                        continue
                if printed(o, c.numbers("2022")) and printed(l, c.numbers("2023")):
                    rows.append({"ticker": c.ticker, "item": name, "tag": tag, "original": o, "later": l,
                                 "differs": really_differs(o, l), "rounding_only": o != l and not really_differs(o, l),
                                 "difference_millions": round((l - o) / 1e6, 3),
                                 "accn_2022": a22, "accn_2023": a23, "fy_end_2022": end22})
                    break
    return pd.DataFrame(rows)


def build():
    rng = random.Random(SEED)
    cos = companies()
    pv, rv = peer_values(cos), restate_values(cos)
    os.makedirs(OUT, exist_ok=True)
    pv.to_csv(f"{OUT}/peer_values.csv", index=False)
    rv.to_csv(f"{OUT}/restate_values.csv", index=False)
    qs, tries = [], 0
    combos = [(y, t) for y in ("2022", "2023", "2024") for t in PEER_ITEMS]
    while len([q for q in qs if q["family"] == "peer"]) < N_PEER and tries < 5000:
        tries += 1
        year, tag = combos[len(qs) % len(combos)] if tries < 2000 else rng.choice(combos)
        pool = pv[(pv.year == year) & (pv.tag == tag)]
        if len(pool) < K_PEER:
            continue
        g = pool.sample(K_PEER, random_state=rng.randrange(10 ** 9)).sort_values("ratio", ascending=False)
        if g.ratio.iloc[0] < 1.05 * g.ratio.iloc[1]:
            continue
        tick = sorted(g.ticker)
        qs.append({"id": f"peer{len(qs) + 1:03d}", "family": "peer", "year": year, "item": tag,
                   "files": [[t, year] for t in tick],
                   "question": (f"Consider these {K_PEER} companies (tickers): {', '.join(tick)}. Using each "
                                f"company's fiscal {year} annual report, which company had the highest ratio of "
                                f"{PEER_ITEMS[tag]} to total assets at its fiscal {year} year-end (both taken from "
                                f"the consolidated balance sheet)? Give that company's ticker and the ratio in percent."),
                   "gold": {"ticker": g.ticker.iloc[0], "ratio": float(g.ratio.iloc[0]),
                            "all": {r.ticker: r.ratio for r in g.itertuples()}}})
    n_peer = len(qs)
    plan = [0] * 4 + [1] * 10 + [2] * 10 + [3] * 6   # how many of the 6 companies differ
    items = list(RESTATE_ITEMS)
    for k, n_diff in enumerate(plan[:N_RESTATE]):
        for _ in range(200):
            item = items[(k + _) % len(items)]
            pool = rv[rv.item == item]
            d, s = pool[pool.differs], pool[~pool.differs]
            if len(d) < n_diff or len(s) < K_RESTATE - n_diff:
                continue
            g = pd.concat([d.sample(n_diff, random_state=rng.randrange(10 ** 9)),
                           s.sample(K_RESTATE - n_diff, random_state=rng.randrange(10 ** 9))])
            if g.ticker.nunique() < K_RESTATE:
                continue
            tick = sorted(g.ticker)
            qs.append({"id": f"restate{len(qs) - n_peer + 1:03d}", "family": "restate", "year": "2022-2023",
                       "item": item, "files": [[t, y] for t in tick for y in ("2022", "2023")],
                       "question": (f"Consider these {K_RESTATE} companies (tickers): {', '.join(tick)}. For each "
                                    f"company, compare {RESTATE_ITEMS[item][1]} as originally reported in its fiscal "
                                    f"2022 annual report with the same fiscal-2022 figure shown as the prior-year "
                                    f"comparative in its fiscal 2023 annual report. For which companies do the two "
                                    f"figures differ? Ignore differences that come only from rounding or from a "
                                    f"change in the unit of presentation (thousands vs millions). For each company "
                                    f"whose figures differ, give the difference (figure in the 2023 report minus "
                                    f"figure in the 2022 report) in millions of US dollars."),
                       "gold": {"differing": {r.ticker: r.difference_millions for r in g[g.differs].itertuples()},
                                "same": sorted(g[~g.differs].ticker)}})
            break
    with open(f"{OUT}/questions.jsonl", "w", encoding="utf-8") as fh:
        for q in qs:
            fh.write(json.dumps(q, ensure_ascii=False) + "\n")
    return cos, pv, rv, qs


if __name__ == "__main__":
    cos, pv, rv, qs = build()
    ok = sum(1 for c in cos for y in ("2022", "2023", "2024") if c.filing(y))
    print("companies with facts:", len(cos), "| report files matched to a 10-K:", ok, "of", 3 * len(cos))
    print("peer values:", len(pv), "from", pv.ticker.nunique(), "companies;", pv.groupby("tag").size().to_dict())
    print("restate values:", len(rv), "from", rv.ticker.nunique(), "companies")
    print(rv.groupby("item").differs.agg(["size", "sum", "mean"]).round(3))
    print("questions:", collections.Counter(q["family"] for q in qs))
    chars = [sum(os.path.getsize(f"{sec.REPORTS}/{t}/{y}.md") for t, y in q["files"]) for q in qs]
    print("bytes per question: mean", int(sum(chars) / len(chars)), "min", min(chars), "max", max(chars))
    for q in qs[:2] + qs[-2:]:
        print(json.dumps(q, ensure_ascii=False)[:700])
