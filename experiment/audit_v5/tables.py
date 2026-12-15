"""Simplest-first tables from the test-year 10-K only (thread "Build quarterly and nonfinancial tables from 10-K").

Two tables, each built in two parts: an LLM agent copies figures with a quote and line number from 10K_FY{t}
(no judgement), then this program checks every quote against the store and does all arithmetic.

  python3 -m experiment.audit_v5.tables prompt qtr <case> <run>       # prints the copier prompt
  python3 -m experiment.audit_v5.tables prompt nonfin <case> <run>
  python3 -m experiment.audit_v5.tables build <case> <run>            # writes runs/<run>/tables.md and .json

1) Quarterly table: four quarters of fiscal t (and fiscal t-1 when the same 10-K shows them) for revenue, COGS,
   gross profit, net income, AR, inventory (with work in process), reserves/allowances, accrued liabilities and
   operating cash flow. Year-end balances and full-year flows come from the primary statements. Program part:
   implied Q4 = full year - (Q1+Q2+Q3) for flow items when Q4 is not printed, sum check, gross margin per quarter,
   quarter-on-quarter change.
2) Nonfinancial table (Brazel, Jones & Zimbelman 2009, Journal of Accounting Research 47(5)): employees, stores or
   branches, facilities, square footage, capacity, units, customers. Program part: growth of each measure,
   revenue growth from the same 10-K, and the gap (revenue growth - measure growth). Brazel et al. found that
   fraud firms show a larger positive gap than their non-fraud peers. No threshold is applied here.
"""
import json
import os
import sys

from experiment.audit_v5.fscore import near_ok
from experiment.audit_v5.store import ROOT
from experiment.audit_v5.verify import check_claim

FLOW = ["revenue", "cogs", "gross_profit", "operating_income", "net_income", "operating_cash_flow"]
BAL = ["accounts_receivable", "allowance_doubtful_accounts", "inventory_total", "inventory_raw_materials",
       "inventory_wip", "inventory_finished_goods", "inventory_reserve", "warranty_reserve",
       "accrued_liabilities", "other_reserves"]

CMDS = """Use ONLY these commands (Bash), and only on document 10K_FY{t}:
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} outline 10K_FY{t}`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} search "words" --form 10-K [--max 20]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} read 10K_FY{t} [--start N] [--n 150]`
  and `python3 -c` to write the output. Ignore search hits in any other document. Do not open any other file, do \
not use the web, and do not try to work out which real company this is. You only COPY numbers; you do not judge \
anything and you do not compute anything (the program does all arithmetic)."""

QTR = """Your step: copy quarterly and year-end figures from the fiscal-{t} annual report (10K_FY{t}) of a \
U.S.-listed company (industry: {sic_desc}).
""" + CMDS + """

Where to look: the note usually titled "Quarterly Financial Data (Unaudited)" or "Selected Quarterly Financial \
Data" (it may be in Item 8, Item 6 or an exhibit 13 section of the same document), the primary statements, the \
inventory note, the allowance / valuation-reserve schedule (often Schedule II), the accrued-liabilities note, and \
MD&A text that states a quarter's figure.

Periods (use exactly these keys): "FY{t}Q1", "FY{t}Q2", "FY{t}Q3", "FY{t}Q4", "FY{t}" (full year for income and \
cash-flow items; fiscal year-end for balance-sheet items), and "FY{tm1}Q1".."FY{tm1}Q4", "FY{tm1}" when the same \
document prints them. For a balance-sheet item a quarter key means the balance at that quarter's end.
Items (use exactly these names):
  flow items: {flow}
  balance items: {bal}
  ("accrued_liabilities": the total of accrued liabilities if printed; if only separate accrued lines are printed, \
  copy each as "accrued_liabilities_2", "accrued_liabilities_3", ... with its name in "label". \
  "other_reserves": any other named reserve, allowance or valuation account, e.g. returns, rebates, \
  restructuring, deferred-tax valuation allowance; not ordinary accruals such as payroll; put its name in "label"; \
  you may add "other_reserves_2", "other_reserves_3".)
Always fill "label" with the row label as printed.
Copy a value only if the document prints it for that period. Do not add up quarters, do not subtract, do not \
convert. A period the document does not print is simply left out. Copy the number as printed (in the table's \
units; a figure in parentheses is negative).

Write data/audit_v5/{case}/runs/{run}/tables/qtr_inputs.json (use python3) as:
{{"units": "thousands|millions|dollars", "fiscal_year_end": "month day as printed", \
"quarterly_note_found": true, "quarterly_note_line": 0, \
"items": {{"revenue": {{"FY{t}Q1": {{"value": 0, "doc_id": "10K_FY{t}", "line": 0, \
"quote": "the whole table line, label included, copied exactly from read output", "label": "row label"}}, ...}}, ...}}, \
"not_found": ["items you looked for and the document does not print for any quarter"]}}
Keep your final reply to one line: "done: output <file>"."""

NONFIN = """Your step: copy nonfinancial operating measures from the fiscal-{t} annual report (10K_FY{t}) of a \
U.S.-listed company (industry: {sic_desc}).
""" + CMDS + """

A nonfinancial measure counts physical or operating size, not money: number of employees (full-time, total, \
full-time equivalent), stores, branches, offices, restaurants, plants or facilities, square footage of \
facilities or selling space, production capacity, units produced or shipped, customers or accounts, \
subscribers, patents, beds, rigs, wells, acres, and similar. Do NOT copy dollar amounts (backlog in dollars, \
revenue per employee, and so on).
Where to look: Item 1 Business (employees section), Item 2 Properties, MD&A, and the notes.
For each measure, copy the fiscal-{t} value and, ONLY if this same document prints it, the fiscal-{tm1} value \
of the SAME measure with the same scope (each with its own line and quote; one quote may serve both if both \
numbers are in it). Also copy total revenue for fiscal {t} and {tm1} from the income statement.

Write data/audit_v5/{case}/runs/{run}/tables/nonfin_inputs.json (use python3) as:
{{"revenue_units": "thousands|millions|dollars", \
"revenue": {{"{t}": {{"value": 0, "doc_id": "10K_FY{t}", "line": 0, "quote": "..."}}, "{tm1}": {{...}}}}, \
"measures": [{{"name": "employees (total, at year end)", "unit": "people", "scope": "what is counted, as stated", \
"{t}": {{"value": 0, "doc_id": "10K_FY{t}", "line": 0, "quote": "exact text from read output"}}, \
"{tm1}": {{...}} or null}}, ...], \
"looked_for_not_found": ["measures you searched for and did not find"]}}
Keep your final reply to one line: "done: output <file>"."""


def meta(case):
    return json.load(open(f"{ROOT}/{case}/store/case.json"))


def prompt(kind, case, run):
    m = meta(case)
    t = m["fiscal_year"]
    kw = dict(case=case, run=run, t=t, tm1=t - 1, sic_desc=m["sic_desc"], flow=", ".join(FLOW), bal=", ".join(BAL),
              agent=f"tbl_{kind}")
    os.makedirs(f"{ROOT}/{case}/runs/{run}/tables", exist_ok=True)
    return (QTR if kind == "qtr" else NONFIN).format(**kw)


def checked(case, v, key):
    """value if the quote is in the cited document (same rule as fscore.py), else None"""
    if not isinstance(v, dict) or v.get("value") is None:
        return None, "missing"
    rec = {"id": key, "kind": "figure", "doc_id": v.get("doc_id"), "line": v.get("line"), "quote": v.get("quote"),
           "value": v.get("value")}
    if check_claim(case, rec)["status"] == "pass" or near_ok(case, v):
        return float(v["value"]), "ok"
    return None, "quote failed"


def fmt(x, pct=False):
    if x is None:
        return "—"
    if pct:
        return f"{x:+.1%}"
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.2f}"


def build_qtr(case, run, t):
    p = f"{ROOT}/{case}/runs/{run}/tables/qtr_inputs.json"
    d = json.load(open(p))
    years = [t - 1, t]
    periods = [f"FY{y}Q{q}" for y in years for q in (1, 2, 3, 4)] + [f"FY{y}" for y in years]
    val, src, bad = {}, {}, []
    for item, per in (d.get("items") or {}).items():
        for k, v in (per or {}).items():
            x, st = checked(case, v, f"{item}:{k}")
            if st == "ok":
                val[(item, k)] = x
                src[(item, k)] = f"line {v.get('line')}"
            elif st == "quote failed":
                bad.append(f"{item}:{k}")
    implied = {}
    for item in d.get("items") or {}:
        is_flow = item in FLOW
        for y in years:
            q = [val.get((item, f"FY{y}Q{i}")) for i in (1, 2, 3, 4)]
            fy = val.get((item, f"FY{y}"))
            if is_flow and q[3] is None and fy is not None and None not in q[:3]:
                implied[(item, f"FY{y}Q4")] = fy - sum(q[:3])
            if not is_flow and q[3] is None and fy is not None:
                implied[(item, f"FY{y}Q4")] = fy          # fourth-quarter end = fiscal year end
    allv = {**implied, **val}
    rows, checks = [], []
    for item in d.get("items") or {}:
        if not any((item, k) in allv for k in periods):
            continue
        cells = []
        for k in periods:
            x = allv.get((item, k))
            cells.append(fmt(x) + ("*" if (item, k) in implied and (item, k) not in val else ""))
        lab = next((v.get("label") for v in (d["items"][item] or {}).values() if isinstance(v, dict) and v.get("label")), "")
        rows.append((f"{item} ({lab})" if lab and lab.lower().replace(" ", "_") != item else item, cells))
        if item in FLOW:
            for y in years:
                q = [val.get((item, f"FY{y}Q{i}")) for i in (1, 2, 3, 4)]
                fy = val.get((item, f"FY{y}"))
                if None not in q and fy is not None and abs(sum(q) - fy) > max(1, 0.005 * abs(fy)):
                    checks.append(f"{item} FY{y}: quarters add to {sum(q):,.0f}, full year {fy:,.0f}")
    derived = []
    for y in years:
        for i in (1, 2, 3, 4):
            k = f"FY{y}Q{i}"
            r, g = allv.get(("revenue", k)), allv.get(("gross_profit", k))
            c = allv.get(("cogs", k))
            if g is None and r is not None and c is not None:
                g = r - c
            if r:
                derived.append(("gross margin", k, None if g is None else g / r))
    qoq = []
    for item in ("accounts_receivable", "inventory_total", "inventory_wip", "revenue", "cogs"):
        seq = [(f"FY{y}Q{i}", allv.get((item, f"FY{y}Q{i}"))) for y in years for i in (1, 2, 3, 4)]
        for (k0, a), (k1, b) in zip(seq, seq[1:]):
            if a and b is not None:
                qoq.append((item, k1, (b - a) / abs(a)))
    nf = d.get("not_found") or []
    return dict(units=d.get("units"), periods=periods, rows=rows, derived=derived, qoq=qoq, checks=checks,
                failed_quotes=bad, not_found=nf, quarterly_note_found=d.get("quarterly_note_found"),
                quarterly_note_line=d.get("quarterly_note_line"))


def build_nonfin(case, run, t):
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/tables/nonfin_inputs.json"))
    r1, s1 = checked(case, (d.get("revenue") or {}).get(str(t)), "revenue:t")
    r0, s0 = checked(case, (d.get("revenue") or {}).get(str(t - 1)), "revenue:t-1")
    rg = (r1 - r0) / abs(r0) if r1 is not None and r0 else None
    rows, bad = [], []
    for m in d.get("measures") or []:
        x1, a = checked(case, m.get(str(t)), m["name"])
        x0, b = checked(case, m.get(str(t - 1)), m["name"] + " prior")
        if a == "quote failed" or b == "quote failed":
            bad.append(m["name"])
        g = (x1 - x0) / abs(x0) if x1 is not None and x0 else None
        gap = rg - g if rg is not None and g is not None else None
        rows.append(dict(name=m["name"], unit=m.get("unit"), scope=m.get("scope"), prior=x0, cur=x1, growth=g, gap=gap,
                         line_cur=(m.get(str(t)) or {}).get("line"), line_prior=(m.get(str(t - 1)) or {}).get("line")))
    return dict(revenue=(r0, r1), revenue_growth=rg, revenue_status=(s0, s1), rows=rows, failed_quotes=bad,
                not_found=d.get("looked_for_not_found") or [])


def build(case, run):
    t = meta(case)["fiscal_year"]
    out = {"case": case, "fiscal_year": t}
    md = [f"# {case}: tables from 10K_FY{t} only (run {run})", ""]
    base = f"{ROOT}/{case}/runs/{run}/tables"
    if os.path.exists(f"{base}/qtr_inputs.json"):
        q = build_qtr(case, run, t)
        out["qtr"] = q
        md += [f"## Quarterly table (units: {q['units']})", "",
               f"Quarterly note found: {q['quarterly_note_found']} (line {q['quarterly_note_line']}). "
               "* = computed by the program (Q4 = full year - Q1..Q3 for flows; Q4 end = year end for balances). "
               "— = not printed in this 10-K.", "",
               "| item | " + " | ".join(q["periods"]) + " |", "|---" * (len(q["periods"]) + 1) + "|"]
        md += [f"| {it} | " + " | ".join(c) + " |" for it, c in q["rows"]]
        if q["derived"]:
            md += ["", "Gross margin by quarter: " + ", ".join(f"{k} {fmt(v, True) if v is not None else '—'}"
                                                         for _, k, v in q["derived"])]
        if q["qoq"]:
            md += ["", "Quarter-on-quarter change: " + "; ".join(f"{it} {k} {v:+.1%}" for it, k, v in q["qoq"])]
        md += ["", "Sum checks: " + ("; ".join(q["checks"]) or "all printed quarters add to the full year"),
               "Quotes that failed the check (value dropped): " + (", ".join(q["failed_quotes"]) or "none"),
               "Copier says not printed: " + (", ".join(q["not_found"]) or "—"), ""]
    if os.path.exists(f"{base}/nonfin_inputs.json"):
        n = build_nonfin(case, run, t)
        out["nonfin"] = n
        r0, r1 = n["revenue"]
        md += [f"## Nonfinancial measures vs revenue (Brazel et al. 2009)", "",
               f"Revenue FY{t-1} {fmt(r0)} -> FY{t} {fmt(r1)}: growth {fmt(n['revenue_growth'], True)}", "",
               f"| measure | unit | FY{t-1} | FY{t} | growth | gap (revenue growth - measure growth) | lines |",
               "|---|---|---|---|---|---|---|"]
        for r in n["rows"]:
            md.append(f"| {r['name']} | {r['unit']} | {fmt(r['prior'])} | {fmt(r['cur'])} | {fmt(r['growth'], True)} "
                      f"| {fmt(r['gap'], True)} | {r['line_prior'] or '—'} / {r['line_cur'] or '—'} |")
        md += ["", "Quotes that failed the check (value dropped): " + (", ".join(n["failed_quotes"]) or "none"),
               "Looked for, not found: " + (", ".join(n["not_found"]) or "—"), ""]
    open(f"{base}/tables.md", "w").write("\n".join(md))
    json.dump(out, open(f"{base}/tables.json", "w"), indent=1, default=str)
    print("\n".join(md))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "prompt":
        print(prompt(a[1], a[2], a[3]))
    elif a[0] == "build":
        build(a[1], a[2])
