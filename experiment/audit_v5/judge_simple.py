"""Simplest-first judging step that uses the two tables (thread "Build quarterly and nonfinancial tables from 10-K").

  python3 -m experiment.audit_v5.judge_simple signals <case> <run>     # tables.json -> signals.md (program only)
  python3 -m experiment.audit_v5.judge_simple prompt <case> <run> <k>  # judge prompt, repeat k
  python3 -m experiment.audit_v5.judge_simple check <case> <run> <k>   # verify the judge's quotes
  python3 -m experiment.audit_v5.judge_simple pair <x> <y> <run>       # compare two companies' probabilities
  (add --s12 to prompt / check / pair for the version that also reads Steps 1-2, steps12.py; outputs judge_s12_<k>)

Design (results/audit_v5 design doc, Step 3 program part + a one-agent Step 4):
  The program turns the tables into signals; it applies no threshold and makes no judgement, it only ranks.
  S-Q  quarterly expectation gaps (PCAOB AS 2305, analytical procedures: set an expectation, then look at the
       difference). Expectation: a balance moves with its driver, e.g. inventory and work in process with cost of
       sales, receivables with revenue: expected = previous balance x (1 + driver change); difference = actual -
       expected, quarter on quarter and year on year, ranked by the size of the difference.
  S-X  the same figure printed differently in two documents, and printed quarters that do not add to the year.
  S-B  Brazel, Jones & Zimbelman (2009): revenue growth minus growth of each nonfinancial measure.
  The judge agent reads the signals, may go back to the same documents the tables came from to look for an
  innocent explanation, and gives one probability per company with cited evidence. The program checks every quote.
  Two companies are compared by their probabilities.
"""
import json
import os
import sys

from experiment.audit_v5.store import ROOT
from experiment.audit_v5.tables import quarter_docs
from experiment.audit_v5.verify import check_claim

DRIVERS = [  # (item, driver, what the expectation means)
    ("accounts_receivable", "revenue", "receivables should move with sales"),
    ("inventory_total", "cogs", "inventory should move with cost of sales"),
    ("inventory_wip", "cogs", "work in process should move with cost of sales"),
    ("inventory_raw_materials", "cogs", "raw materials should move with cost of sales"),
    ("inventory_finished_goods", "cogs", "finished goods should move with cost of sales"),
    ("allowance_doubtful_accounts", "accounts_receivable", "the bad-debt allowance should move with receivables"),
    ("inventory_reserve", "inventory_total", "the inventory reserve should move with inventory"),
    ("warranty_reserve", "revenue", "the warranty reserve should move with sales"),
]


def tdir(case, run):
    return f"{ROOT}/{case}/runs/{run}/tables"


def fy(case):
    return json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"]


def pct(x):
    return "—" if x is None else f"{x:+.1%}"


def num(x):
    return "—" if x is None else (f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.2f}")


def signals(case, run):
    t = fy(case)
    T = json.load(open(f"{tdir(case, run)}/tables.json"))
    q, n = T.get("qtr") or {}, T.get("nonfin") or {}
    v, src = q.get("values", {}), q.get("sources", {})
    ni = abs((v.get("net_income") or {}).get(f"FY{t}") or 0) or None
    seq = [f"FY{t - 1}Q4"] + [f"FY{t}Q{i}" for i in (1, 2, 3, 4)]
    gaps = []

    def gap(item, drv, why, k0, k1, a, b, label):
        x0, x1, d0, d1 = abs(a[k0]), abs(a[k1]), abs(b[k0]), abs(b[k1])   # reserves may be printed negative
        cd = (d1 - d0) / d0
        expected = x0 * (1 + cd)                          # AS 2305: expectation from the driver
        diff = x1 - expected
        gaps.append(dict(item=item, driver=drv, why=why, period=label, item_change=(x1 - x0) / x0, driver_change=cd,
                         actual=x1, expected=expected, diff=diff, share_ni=diff / ni if ni else None,
                         src=f"{src.get(item, {}).get(k0)} -> {src.get(item, {}).get(k1)}"))

    for item, drv, why in DRIVERS:
        a, b = v.get(item) or {}, v.get(drv) or {}
        for k0, k1 in zip(seq, seq[1:]):
            if a.get(k0) and a.get(k1) is not None and b.get(k0) and b.get(k1) is not None:
                gap(item, drv, why, k0, k1, a, b, k1)
        y0, y1 = f"FY{t - 1}", f"FY{t}"
        if a.get(y0) and a.get(y1) is not None and b.get(y0) and b.get(y1) is not None:
            gap(item, drv, why, y0, y1, a, b, f"{y1} vs {y0}")
    gaps.sort(key=lambda g: -abs(g["diff"]))
    out = [f"# Signals for {case}, fiscal {t} (program output; run {run})", "",
           "Every figure below was copied from the company's filings with a quote that a program checked, or computed "
           "by a program from such figures. Nothing here is a conclusion. Units: " + str(q.get("units")) + ".", "",
           "## S-Q: quarterly expectation gaps (AS 2305), largest first", "",
           "Expectation: a balance moves with its driver. expected = previous balance x (1 + driver change); "
           "difference = actual - expected. Balances are quarter-end to quarter-end; driver changes are quarter flow "
           "to quarter flow (or year to year). Reserves and allowances are compared in absolute size. "
           "'share of NI' = difference / |fiscal-year net income|. Ranked by the size of the difference.", "",
           "| id | item | driver | period | item change | driver change | expected | actual | difference | share of NI | sources |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, g in enumerate(gaps, 1):
        g["id"] = f"SQ{i}"
        out.append(f"| SQ{i} | {g['item']} | {g['driver']} | {g['period']} | {pct(g['item_change'])} | "
                   f"{pct(g['driver_change'])} | {num(g['expected'])} | {num(g['actual'])} | {num(g['diff'])} | "
                   f"{pct(g['share_ni'])} | {g['src']} |")
    if not gaps:
        out.append("(no item has both a balance and its driver for two consecutive periods)")
    out += ["", "## S-X: the same figure printed differently, and quarters that do not add up", ""]
    xs = [f"- SX{i}: {c}" for i, c in enumerate((q.get("conflicts") or []) + (q.get("checks") or []), 1)]
    out += xs or ["(none)"]
    out += ["", "## S-B: Brazel et al. (2009) revenue growth vs nonfinancial measures", "",
            f"Revenue growth fiscal {t} vs {t - 1}: {pct(n.get('revenue_growth'))}. gap = revenue growth - measure growth; "
            "a positive gap means revenue grew faster than the operating base.", "",
            "| id | measure | unit | prior | current | growth | gap | lines (prior / current) |", "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(n.get("rows") or [], 1):
        out.append(f"| SB{i} | {r['name']} | {r['unit']} | {num(r['prior'])} | {num(r['cur'])} | {pct(r['growth'])} | "
                   f"{pct(r['gap'])} | {r['line_prior'] or '—'} / {r['line_cur'] or '—'} |")
    out += ["", "## The two tables", "", open(f"{tdir(case, run)}/tables.md").read()]
    p = f"{tdir(case, run)}/signals.md"
    open(p, "w").write("\n".join(out))
    json.dump(gaps, open(f"{tdir(case, run)}/signals_q.json", "w"), indent=1)
    print(p, len(gaps), "quarterly gaps")


JUDGE = """Your step: overall evaluation (PCAOB AS 2810) for ONE U.S.-listed company (industry: {sic}), fiscal {t}. \
Question: how likely is it that the fiscal-{t} financial statements are materially misstated on purpose (fraud)?

First read the file {sig} (with cat). It lists program-computed signals: quarterly expectation gaps (S-Q), figures \
printed differently in two documents (S-X), and revenue growth vs nonfinancial measures (S-B), followed by the two \
tables they come from. A signal is only a difference from an expectation; it is not evidence of fraud by itself.
Then you may go back to the documents the tables came from, and only these: {docs}
  `V5_AGENT=judge_simple python3 -m experiment.audit_v5.store {case} search "words" --docs {doc_csv} [--max 20]`
  `V5_AGENT=judge_simple python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 150]`
Use them to look for the company's own explanation of the largest signals (MD&A, inventory and revenue notes) and \
to decide whether that explanation can be checked against other figures or is only management's word. Do not open \
any other file, do not use the web, and do not try to work out which real company this is.

Most listed companies do not commit fraud, and most signals have innocent causes (growth, seasonality, a new \
customer, an acquisition). Raise the probability only for a signal that is large relative to the company, whose \
innocent explanation is missing, contradicted by other figures, or only management's word.

Write ONE JSON file {out} (use python3) with keys:
{{"probability": 0.0, "summary": "two sentences", "issues": [{{"rank": 1, "account": "", "signal_ids": ["SQ1"], \
"concern": "what might be misstated and in which direction", "innocent_explanation": {{"found": true, \
"type": "verifiable|management_only|none", "text": ""}}, "evidence": [{{"doc_id": "", "line": 0, \
"quote": "exact text copied from read output"}}]}}], "signals_dismissed": [{{"signal_ids": [], "why": ""}}]}}
Give at most 3 issues, most suspicious first. Your final reply is one line: "done: output {out}"."""


S12_ADD = """

Steps 1 and 2 have been done. Also read {s12} (with cat): the risk profile (K1..), the fraud hypotheses (H1..) and the fraud-triangle table; 'counted' marks triangle items backed by a checked quote. Test EVERY hypothesis against the signals and the documents before you give the probability (Step 3, AS 1105 / AS 2305 / AS 2501): look for its footprint and for the evidence that would refute it. Pressure or opportunity alone is not evidence of misstatement; use the counted triangle items only to weigh how suspicious a supported hypothesis is. Add to your JSON the key "hypotheses": [{{"id": "H1", "conclusion": "supported|refuted|uncertain", "why": "", "evidence": [{{"doc_id": "", "line": 0, "quote": ""}}]}}], and in each issue the key "hypothesis_ids"."""


def judge_out(case, run, k, s12=False):
    return f"{tdir(case, run)}/judge{'_s12' if s12 else ''}_{k}.json"


def prompt(case, run, k, s12=False):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    t = meta["fiscal_year"]
    docs = [d["doc_id"] for d in quarter_docs(case, t)] + [f"10K_FY{t}", f"10K_FY{t - 1}"]
    out = judge_out(case, run, k, s12)
    p = JUDGE.format(case=case, t=t, sic=meta["sic_desc"], sig=f"{tdir(case, run)}/signals.md",
                     docs=", ".join(docs), doc_csv=",".join(docs), out=out)
    if s12:
        last = p.rindex("Your final reply")
        p = p[:last].rstrip() + S12_ADD.format(s12=f"{tdir(case, run)}/steps12.md") + "\n" + p[last:]
    return p


def check(case, run, k, s12=False):
    j = json.load(open(judge_out(case, run, k, s12)))
    ok = bad = 0
    for iss in j.get("issues", []) + j.get("hypotheses", []):
        for e in iss.get("evidence", []):
            r = check_claim(case, {"id": "q", "kind": "narrative", "doc_id": e.get("doc_id"), "line": e.get("line"),
                                   "quote": e.get("quote"), "value": ""})
            e["check"] = r["status"]
            ok += r["status"] == "pass"
            bad += r["status"] != "pass"
    json.dump(j, open(judge_out(case, run, k, s12).replace(".json", "_checked.json"), "w"), indent=1)
    print(f"{case} judge {k}: p={j.get('probability')} quotes pass {ok}, fail {bad}")
    return j


def pair(x, y, run, s12=False):
    res = []
    for c in (x, y):
        ps = []
        k = 1
        while os.path.exists(judge_out(c, run, k, s12)):
            ps.append(float(json.load(open(judge_out(c, run, k, s12)))["probability"]))
            k += 1
        res.append(sum(ps) / len(ps) if ps else None)
    print(f"{x} {res[0]}  {y} {res[1]}  higher: {x if res[0] > res[1] else y if res[1] > res[0] else 'tie'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "signals":
        signals(a[1], a[2])
    elif a[0] == "prompt":                              # add --s12 to include Steps 1 and 2
        print(prompt(a[1], a[2], a[3], "--s12" in a))
    elif a[0] == "check":
        check(a[1], a[2], a[3], "--s12" in a)
    elif a[0] == "pair":
        pair(a[1], a[2], a[3], "--s12" in a)
