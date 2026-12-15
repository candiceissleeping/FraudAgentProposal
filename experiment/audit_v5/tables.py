"""Simplest-first tables (thread "Build quarterly and nonfinancial tables from 10-K").

Inputs (user decision 2026-12-15): the fiscal-t 10-K, the fiscal-t 10-Qs (and 10-Q/As) filed on or before T, and
the fiscal-(t-1) 10-K (for prior-year nonfinancial measures). Nothing else.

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

CMDS = """Use ONLY these commands (Bash), and only on these documents: {docs}
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} outline <doc_id>`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} search "words" --docs {doc_csv} [--max 20]`
  `V5_AGENT={agent} python3 -m experiment.audit_v5.store {case} read <doc_id> [--start N] [--n 150]`
  and `python3 -c` to write the output. Do not open any other document or file, do not use the web, and do not \
try to work out which real company this is. You only COPY numbers; you do not judge anything and you do not \
compute anything (the program does all arithmetic)."""

QTR = """Your step: copy quarterly and year-end figures for fiscal {t} of a U.S.-listed company (industry: \
{sic_desc}) from its fiscal-{t} annual report and its fiscal-{t} quarterly reports.
""" + CMDS + """

Documents and what each is for:
{doc_lines}
Where to look: each 10-Q's balance sheet, income statement, cash flow statement and notes (inventory note with raw \
materials / work in process / finished goods, allowance and reserve notes, accrued liabilities); in the 10-K the \
note usually titled "Quarterly Financial Data (Unaudited)" or "Selected Quarterly Financial Data", the primary \
statements, the inventory note, the allowance / valuation-reserve schedule (often Schedule II) and the \
accrued-liabilities note.

Period keys (use exactly these):
  "FY{t}Q1".."FY{t}Q4": a flow item's amount for that three-month quarter; a balance item's balance at that \
quarter's end. "FY{t}H1", "FY{t}9M": year-to-date flow amounts as printed (six and nine months; cash-flow \
statements in 10-Qs are usually only year-to-date). "FY{t}": full year (flows) or fiscal year end (balances). \
"FY{tm1}Q1".."FY{tm1}Q4", "FY{tm1}H1", "FY{tm1}9M", "FY{tm1}": the same for fiscal {tm1}, only as printed in \
these documents (comparative columns).
Items (use exactly these names):
  flow items: {flow}
  balance items: {bal}
  ("accrued_liabilities": the total of accrued liabilities if printed; if only separate accrued lines are printed, \
  copy each as "accrued_liabilities_2", "accrued_liabilities_3", ... with its name in "label". \
  "other_reserves": any other named reserve, allowance or valuation account, e.g. returns, rebates, \
  restructuring, deferred-tax valuation allowance; not ordinary accruals such as payroll; put its name in "label"; \
  you may add "other_reserves_2", "other_reserves_3". Use the same item name for the same row in every document.)
Copy a value only if a document prints it for that period. Do not add up quarters, do not subtract, do not \
convert. Copy the number as printed in the table's units (a figure in parentheses is negative); if documents \
use different units, note it in "units_note". Prefer the document that first reports the period (the 10-Q for \
Q1-Q3, the 10-K for Q4 and the year). If a LATER document (a 10-Q/A, a later 10-Q's comparative column, or the \
10-K) prints a DIFFERENT number for the same item and period, add it under "alt" inside that entry (same fields). \
Always fill "label" with the row label as printed.

Write data/audit_v5/{case}/runs/{run}/tables/qtr_inputs.json (use python3) as:
{{"units": "thousands|millions|dollars", "units_note": "", "fiscal_year_end": "month day as printed", \
"quarterly_note_found": true, "quarterly_note_line": 0, \
"items": {{"inventory_wip": {{"FY{t}Q1": {{"value": 0, "doc_id": "...", "line": 0, \
"quote": "the whole table line, label included, copied exactly from read output", "label": "row label", \
"alt": null}}, ...}}, ...}}, \
"not_found": ["items you looked for that no document prints, and for which periods"]}}
Keep your final reply to one line: "done: output <file>"."""

NONFIN = """Your step: copy nonfinancial operating measures for fiscal {t} and {tm1} of a U.S.-listed company \
(industry: {sic_desc}) from its annual reports 10K_FY{t} and 10K_FY{tm1}.
""" + CMDS + """

A nonfinancial measure counts physical or operating size, not money: number of employees (full-time, total, \
full-time equivalent), stores, branches, offices, restaurants, plants or facilities, square footage of \
facilities or selling space, production capacity, units produced or shipped, customers or accounts, \
subscribers, patents, beds, rigs, wells, acres, and similar. Do NOT copy dollar amounts (backlog in dollars, \
revenue per employee, and so on).
Where to look: Item 1 Business (employees section), Item 2 Properties, MD&A, and the notes.
For each measure, copy the fiscal-{t} value from 10K_FY{t} and the fiscal-{tm1} value of the SAME measure with \
the same scope, from 10K_FY{t} if it prints it, otherwise from 10K_FY{tm1} (each with its own doc_id, line and \
quote). If the two reports describe the measure differently (e.g. "full-time" vs "total"), say so in "scope". \
Also copy total revenue for fiscal {t} and {tm1} from the fiscal-{t} income statement.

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


def quarter_docs(case, t):
    """fiscal-t 10-Qs and 10-Q/As: period after the fiscal t-1 year end and before the fiscal t year end"""
    from experiment.audit_v5.store import manifest
    man = manifest(case)
    ends = {d["doc_id"]: d["period"] for d in man if d["doc_id"].startswith("10K_FY")}
    lo, hi = ends.get(f"10K_FY{t - 1}", f"{t - 1}-01-01"), ends[f"10K_FY{t}"]
    qs = [d for d in man if d["form"] in ("10-Q", "10-Q/A") and lo < d["period"] < hi]
    return sorted(qs, key=lambda d: (d["period"], d["filed"]))


def prompt(kind, case, run):
    m = meta(case)
    t = m["fiscal_year"]
    if kind == "qtr":
        qs = quarter_docs(case, t)
        docs = [d["doc_id"] for d in qs] + [f"10K_FY{t}"]
        lines = [f"  {d['doc_id']}: {d['form']} for the quarter ended {d['period']} (filed {d['filed']})" for d in qs]
        lines.append(f"  10K_FY{t}: annual report for fiscal {t} (fourth quarter, year end, quarterly note)")
        if not qs:
            lines.append("  (no fiscal-{t} 10-Q was filed on or before the 10-K; use the 10-K only)".format(t=t))
    else:
        docs = [f"10K_FY{t}", f"10K_FY{t - 1}"]
        lines = []
    kw = dict(case=case, run=run, t=t, tm1=t - 1, sic_desc=m["sic_desc"], flow=", ".join(FLOW), bal=", ".join(BAL),
              agent=f"tbl_{kind}", docs=", ".join(docs), doc_csv=",".join(docs), doc_lines="\n".join(lines))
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
    d = json.load(open(f"{ROOT}/{case}/runs/{run}/tables/qtr_inputs.json"))
    items = d.get("items") or {}
    years = [t - 1, t]
    periods = [f"FY{y}Q{q}" for y in years for q in (1, 2, 3, 4)] + [f"FY{y}" for y in years]
    val, bad, conflicts = {}, [], []
    for item, per in items.items():
        for k, v in (per or {}).items():
            x, st = checked(case, v, f"{item}:{k}")
            if st == "ok":
                val[(item, k)] = x
            elif st == "quote failed":
                bad.append(f"{item}:{k}")
            alt = v.get("alt") if isinstance(v, dict) else None
            if isinstance(alt, dict):
                y, st2 = checked(case, alt, f"{item}:{k}:alt")
                if st2 == "ok" and x is not None and abs(y - x) > 0.5:
                    conflicts.append(f"{item} {k}: {v.get('doc_id')} line {v.get('line')} = {x:,.0f}; "
                                     f"{alt.get('doc_id')} line {alt.get('line')} = {y:,.0f}")
    implied = {}

    def put(key, x):
        if key not in val and x is not None:
            implied[key] = x

    for item in items:
        for y in years:
            g = lambda k: val.get((item, f"FY{y}{k}"))
            if item in FLOW:                             # quarters from year-to-date figures
                q1, h1, m9, fy = g("Q1"), g("H1"), g("9M"), g("")
                q2 = g("Q2") if g("Q2") is not None else (h1 - q1 if h1 is not None and q1 is not None else None)
                put((item, f"FY{y}Q2"), q2)
                if h1 is None and q1 is not None and q2 is not None:
                    h1 = q1 + q2
                q3 = g("Q3") if g("Q3") is not None else (m9 - h1 if m9 is not None and h1 is not None else None)
                put((item, f"FY{y}Q3"), q3)
                if m9 is None and None not in (h1, q3):
                    m9 = h1 + q3
                if g("Q4") is None and fy is not None and m9 is not None:
                    put((item, f"FY{y}Q4"), fy - m9)
            elif g("Q4") is None and g("") is not None:
                put((item, f"FY{y}Q4"), g(""))          # fourth-quarter end = fiscal year end
    allv = {**implied, **val}
    rows, checks = [], []
    for item in items:
        if not any((item, k) in allv for k in periods):
            continue
        cells = [fmt(allv.get((item, k))) + ("*" if (item, k) in implied else "") for k in periods]
        lab = next((v.get("label") for v in (items[item] or {}).values() if isinstance(v, dict) and v.get("label")), "")
        rows.append((f"{item} ({lab})" if lab and lab.lower().replace(" ", "_") != item else item, cells))
        if item in FLOW:
            for y in years:
                q = [val.get((item, f"FY{y}Q{i}")) for i in (1, 2, 3, 4)]
                fy = val.get((item, f"FY{y}"))
                if None not in q and fy is not None and abs(sum(q) - fy) > max(1, 0.005 * abs(fy)):
                    checks.append(f"{item} FY{y}: printed quarters add to {sum(q):,.0f}, full year {fy:,.0f}")
    derived = []
    for y in years:
        for i in (1, 2, 3, 4):
            k = f"FY{y}Q{i}"
            r, g2, c = allv.get(("revenue", k)), allv.get(("gross_profit", k)), allv.get(("cogs", k))
            if g2 is None and r is not None and c is not None:
                g2 = r - c
            if r:
                derived.append(("gross margin", k, None if g2 is None else g2 / r))
    qoq = {}
    for item in ("revenue", "cogs", "accounts_receivable", "inventory_total", "inventory_wip", "inventory_raw_materials",
                 "inventory_finished_goods", "operating_cash_flow"):
        seq = [(f"FY{y}Q{i}", allv.get((item, f"FY{y}Q{i}"))) for y in years for i in (1, 2, 3, 4)]
        ch = [(k1, (b2 - a2) / abs(a2)) for (k0, a2), (k1, b2) in zip(seq, seq[1:]) if a2 and b2 is not None]
        if ch:
            qoq[item] = ch
    ratios = []                                          # simple same-quarter pairings, no thresholds
    for y in years:
        for i in (1, 2, 3, 4):
            k = f"FY{y}Q{i}"
            inv, wip, ar = allv.get(("inventory_total", k)), allv.get(("inventory_wip", k)), allv.get(("accounts_receivable", k))
            rev, cogs = allv.get(("revenue", k)), allv.get(("cogs", k))
            ratios.append((k, wip / inv if wip is not None and inv else None,
                           inv / cogs if inv is not None and cogs else None,
                           ar / rev if ar is not None and rev else None))
    values = {it: {k: allv[(it, k)] for k in periods if (it, k) in allv} for it in items}
    sources = {it: {k: ("computed" if (it, k) in implied else f"{items[it][k].get('doc_id')}:{items[it][k].get('line')}")
                    for k in periods if (it, k) in allv} for it in items}
    return dict(units=d.get("units"), units_note=d.get("units_note"), periods=periods, rows=rows, derived=derived,
                values=values, sources=sources,
                qoq=qoq, ratios=ratios, checks=checks, conflicts=conflicts, failed_quotes=bad,
                not_found=d.get("not_found") or [], quarterly_note_found=d.get("quarterly_note_found"),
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
    md = [f"# {case}: fiscal {t} tables (run {run})", ""]
    base = f"{ROOT}/{case}/runs/{run}/tables"
    if os.path.exists(f"{base}/qtr_inputs.json"):
        q = build_qtr(case, run, t)
        out["qtr"] = q
        md += [f"## Quarterly table (units: {q['units']}{'; ' + q['units_note'] if q['units_note'] else ''})", "",
               f"10-K quarterly note found: {q['quarterly_note_found']} (line {q['quarterly_note_line']}). "
               "* = computed by the program (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = year - 9M for flows; "
               "Q4 end = year end for balances). — = not printed in these documents.", "",
               "| item | " + " | ".join(q["periods"]) + " |", "|---" * (len(q["periods"]) + 1) + "|"]
        md += [f"| {it} | " + " | ".join(c) + " |" for it, c in q["rows"]]
        if q["derived"]:
            md += ["", "Gross margin by quarter: " + ", ".join(f"{k} {fmt(v, True) if v is not None else '—'}"
                                                         for _, k, v in q["derived"])]
        md += ["", "| quarter | WIP / total inventory | inventory / quarterly COGS | AR / quarterly revenue |",
               "|---|---|---|---|"]
        md += [f"| {k} | {fmt(a, True)[1:] if a is not None else '—'} | {fmt(b)} | {fmt(c)} |" for k, a, b, c in q["ratios"]
               if not (a is None and b is None and c is None)]
        if q["qoq"]:
            md += ["", "Quarter-on-quarter change:"]
            md += [f"- {it}: " + ", ".join(f"{k} {v:+.1%}" for k, v in ch) for it, ch in q["qoq"].items()]
        md += ["", "Sum checks: " + ("; ".join(q["checks"]) or "all printed quarters add to the full year"),
               "Same item and period, different number in a later document: " + ("; ".join(q["conflicts"]) or "none"),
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
