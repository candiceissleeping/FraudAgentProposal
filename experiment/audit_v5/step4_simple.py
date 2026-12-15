"""Step 4 by program for the simplest-first pipeline (user 2026-12-15: "如果用程式計算呢").

The agent no longer gives a probability. It fills the same fixed evidence form as the 7/11 version (prompts.py
STEP4: issue, direction, trigger, explanation type, contradiction with both sides quoted, self-corrected, amount),
and step4.py scores it with the same rules as that version: materiality gate (0.5% of total assets or 5% of pretax
income, AS 2105), issues citing the same record merged, hand-set weights (trigger x3, explanation management_only x2
/ none x1.5 / verifiable x0.5, code-verified contradiction x3, unfavourable direction x0.3), firms compared on their
top issue score, then the second-highest.

Input to the form filler: evidence.jsonl, built here from the earlier steps of this pipeline. Only records whose
quote passed the program check, plus program signals. The Step 3/4 judge's probability, summary and issue ranking
are NOT included, so the form does not copy the agent's overall verdict.

  python3 -m experiment.audit_v5.step4_simple evidence <case> <run>   # -> tables/evidence.jsonl
  python3 -m experiment.audit_v5.step4_simple prompt <case> <run>     # form filler prompt -> runs/<run>/step4/simple.json
  python3 -m experiment.audit_v5.step4_simple size prompt|check <case> <run>  # gate base -> tables/size.json
  python3 -m experiment.audit_v5.step4_simple pair <x> <y> <run>      # program score and pair result

Size base (added during the 11-pair run, 2026-12-15): XBRL total assets / pretax income exist only for 10-Ks from
about 2011 on, so for most test firms the gate had no base and no issue could pass it. A copy-only agent now takes
total assets (fiscal-t year end) and income before income taxes (fiscal t) from the fiscal-t 10-K with a quote and
line; the program checks the quote, scales by the printed units, and pair() uses these figures as the gate base for
every firm (in place of what the form filler wrote), so all firms get the same, checked base.
"""
import json
import sys

from experiment.audit_v5 import step4
from experiment.audit_v5.judge_simple import tdir
from experiment.audit_v5.prompts import STEP4
from experiment.audit_v5.store import ROOT


def evidence(case, run):
    d = tdir(case, run)
    s12 = json.load(open(f"{d}/steps12_checked.json"))
    j = json.load(open(f"{d}/judge_s12_1_checked.json"))
    recs, n = [], 0

    def add(src, kind, item, claim, e=None, **extra):
        nonlocal n
        if e is not None and e.get("check") != "pass":
            return
        n += 1
        r = {"id": f"E{n:03d}", "source": src, "kind": kind, "item": item, "claim": claim}
        if e is not None:
            r.update(doc_id=e.get("doc_id"), line=e.get("line"), quote=e.get("quote"))
        r.update(extra)
        recs.append(r)

    for g in json.load(open(f"{d}/signals_q.json")):
        recs.append({"id": g["id"], "source": "program", "kind": "computation", "item": g["item"],
                     "claim": f"{g['item']} {g['period']}: actual {g['actual']:,.0f} vs expected {g['expected']:,.0f} "
                              f"from {g['driver']} (difference {g['diff']:,.0f}; {g['why']})", "sources": g["src"]})
    tbl = json.load(open(f"{d}/tables.json"))
    for i, c in enumerate((tbl.get("qtr") or {}).get("conflicts") or [], 1):
        recs.append({"id": f"SX{i}", "source": "program", "kind": "computation", "item": "cross-document",
                     "claim": "same item and period printed differently: " + c})
    for i, r in enumerate((tbl.get("nonfin") or {}).get("rows") or [], 1):
        if r.get("gap") is not None:
            recs.append({"id": f"SB{i}", "source": "program", "kind": "computation", "item": r["name"],
                         "claim": f"Brazel gap: revenue growth minus {r['name']} growth = {r['gap']:+.1%}"})
    import csv                                           # size base for the materiality gate: XBRL of the same 10-K
    t = json.load(open(f"{ROOT}/{case}/store/case.json"))["fiscal_year"]
    ann = next(r for r in json.load(open(f"{ROOT}/{case}/annual/annual.json")) if r["fy"] == t)
    end = ann["period"][:10]
    pre = ("us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
           "us-gaap:IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments")
    for r in csv.DictReader(open(f"{ROOT}/{case}/store/tables/financials.csv")):
        if r["accn"] != ann["acc"] or r["end"] != end:
            continue
        full = r["start"] and r["start"][:4] in (str(int(end[:4]) - 1), end[:4]) and r["start"][5:7] == \
            f"{(int(end[5:7]) % 12) + 1:02d}" and r["start"] < end
        if r["concept"] == "us-gaap:Assets":
            recs.append({"id": "X1", "source": "program", "kind": "figure", "item": "total assets",
                         "claim": f"total assets at {end}: {r['val']} USD (XBRL of the fiscal-{t} 10-K)"})
        elif r["concept"] in pre and full:
            recs.append({"id": "X2", "source": "program", "kind": "figure", "item": "pretax income",
                         "claim": f"income before income taxes, fiscal {t} (to {end}): {r['val']} USD (XBRL of the fiscal-{t} 10-K)"})
    s1, s2 = s12["step1"], s12["step2"]
    for e in (s1.get("revenue_recognition") or {}).get("evidence", []):
        add("step1", "narrative", "revenue recognition", s1["revenue_recognition"].get("text", ""), e)
    for k in s1.get("key_estimates", []):
        for e in k.get("evidence", []):
            add("step1", "narrative", "estimate", k.get("estimate", ""), e)
    for r in s1.get("risks", []):
        for e in r.get("evidence", []):
            add("step1", "figure", r["account"], f"{r['id']}: {r.get('why', '')}", e)
    hyp = {h["id"]: h for h in s2.get("hypotheses", [])}
    for code, it in (s2.get("triangle") or {}).items():
        for e in it.get("evidence", []):
            add("step2", "narrative", f"fraud triangle {code}", f"{it.get('answer')}: {it.get('note', '')}", e)
    for h in j.get("hypotheses", []):
        hd = hyp.get(h["id"], {})
        add("step3", "narrative", hd.get("account", h["id"]),
            f"{h['id']} ({hd.get('mechanism', '')}) tested: {h['conclusion']}. {h.get('why', '')}")
        for e in h.get("evidence", []):
            add("step3", "figure", hd.get("account", h["id"]), f"evidence for {h['id']}", e)
    for iss in j.get("issues", []):                      # quoted evidence only; no rank, concern or verdict
        for e in iss.get("evidence", []):
            add("step3", "figure", iss.get("account", ""), "evidence", e)
    with open(f"{d}/evidence.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{d}/evidence.jsonl", len(recs), "records")


def prompt(case, run):
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    out = f"{ROOT}/{case}/runs/{run}/step4/simple.json"
    p = STEP4.format(case=case, run=run, out=out, t=meta["fiscal_year"], sic=meta["sic_desc"])
    return p.replace(f"data/audit_v5/{case}/runs/{run}/ledger.jsonl", f"{tdir(case, run)}/evidence.jsonl") \
            .replace("the investigators' working notes (ledger)", "the working notes (evidence list) of the earlier steps")


SIZE = """Your step: copy two figures for fiscal {t} of a U.S.-listed company (industry: {sic}) from its fiscal-{t} \
annual report 10K_FY{t}: (1) total assets at the fiscal-{t} year end, from the balance sheet; (2) income (or loss) \
before income taxes for fiscal {t}, from the income statement (the line printed as income before income taxes / \
provision for income taxes; if the statement has no such line, the line nearest to it, and say which in "label").
Use ONLY these commands (Bash), and only on 10K_FY{t}:
  `V5_AGENT=size python3 -m experiment.audit_v5.store {case} outline 10K_FY{t}`
  `V5_AGENT=size python3 -m experiment.audit_v5.store {case} search "words" --docs 10K_FY{t} [--max 20]`
  `V5_AGENT=size python3 -m experiment.audit_v5.store {case} read 10K_FY{t} [--start N] [--n 150]`
  and `python3 -c` to write the output. Do not open any other document or file, do not use the web, and do not \
try to work out which real company this is. Copy numbers as printed (parentheses = negative); do not compute.
Write {out} (use python3) as:
{{"units": "thousands|millions|dollars (as stated for that statement)", \
"total_assets": {{"value": 0, "doc_id": "10K_FY{t}", "line": 0, "quote": "the whole table line copied exactly from read output", "label": "row label"}}, \
"pretax_income": {{"value": 0, "doc_id": "10K_FY{t}", "line": 0, "quote": "...", "label": "row label"}}}}
Keep your final reply to one line: "done: output {out}"."""

SCALE = {"thousands": 1e3, "millions": 1e6, "dollars": 1.0}


def size(cmd, case, run):
    from experiment.audit_v5.tables import checked
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    out = f"{tdir(case, run)}/size_inputs.json"
    if cmd == "prompt":
        return print(SIZE.format(case=case, t=meta["fiscal_year"], sic=meta["sic_desc"], out=out))
    d = json.load(open(out))
    k = next((v for u, v in SCALE.items() if u in (d.get("units") or "").lower()), None)
    res = {"units": d.get("units")}
    for key in ("total_assets", "pretax_income"):
        v, why = checked(case, d.get(key), key)
        res[key] = v * k if v is not None and k else None
        res[key + "_status"] = why if k else "units unclear"
    json.dump(res, open(f"{tdir(case, run)}/size.json", "w"), indent=1)
    print(case, res)


def pair(x, y, run):
    res = {}
    for c in (x, y):
        sz = json.load(open(f"{tdir(c, run)}/size.json"))
        scores, rows = step4.firm(c, run, "simple", base=(sz["total_assets"], sz["pretax_income"]))
        res[c] = scores
        print(f"{c}: scores {scores}")
        for s, why, name in rows:
            print(f"   {why:13s} {s if s is not None else '-':>6}  {name}")
    ok = step4.compare(res[x], res[y])
    print(f"{x} vs {y}: {'first higher' if ok == 1 else 'second higher' if ok == 0 else 'tie'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"evidence": lambda: evidence(a[1], a[2]), "prompt": lambda: print(prompt(a[1], a[2])),
     "size": lambda: size(a[1], a[2], a[3]), "pair": lambda: pair(a[1], a[2], a[3])}[a[0]]()
