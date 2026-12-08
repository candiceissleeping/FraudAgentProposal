"""Round 8 pilot: same model, different architectures (see results/round8/protocol.md).

Implemented so far
  B0  the whole 10-K and round 7's RISK_TASK in one call (the "original LLM")
  A1  section-by-section reading plus a numbers table computed from XBRL, then one aggregation call

Usage
  python -m experiment.edgar_risk.round8 numbers P14T          # build the numbers table (needs SEC_UA or SEC_CONTACT)
  python -m experiment.edgar_risk.round8 run B0 P14T [--run 1]
  python -m experiment.edgar_risk.round8 run A1 P14T [--run 1]
  python -m experiment.edgar_risk.round8 show P14T

Model calls go through the `claude` command line with all tools disabled (experiment/analyst_questions/run_pilot.py).
Every call is cached under results/round8/runs/<pid>/, so re-running a command does not call the model again.
"""
import argparse
import gzip
import json
import os
import re
import sys
from collections import defaultdict

from . import round7 as r7
from .round7_llm import RISK_SCHEMA, RISK_TASK, SYSTEM as R7_SYSTEM

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analyst_questions"))
import run_pilot as rp  # noqa: E402

PACKETS = "data/round7/packets"
DATA = "data/round8"
RUNS = "results/round8/runs"
SECTION_WORDS = 6000
MIN_SECTION_WORDS = 300

LABELS = {"rev": "Revenue", "cogs": "Cost of revenue", "gp": "Gross profit", "sga": "SG&A", "dep": "Depreciation & amortization",
          "ni": "Net income", "eps_d": "Diluted EPS ($)", "sh_d": "Diluted shares (M)", "cash": "Cash", "ar": "Accounts receivable",
          "inv": "Inventory", "tca": "Current assets", "ppe": "PP&E, net", "ta": "Total assets", "tcl": "Current liabilities",
          "ltd": "Long-term debt", "tl": "Total liabilities", "eq": "Stockholders' equity", "re": "Retained earnings",
          "cfo": "Cash from operations", "cfi": "Cash from investing", "cff": "Cash from financing"}


# ---------------------------------------------------------------- inputs
def pair_row(pid):
    for row in r7._pairs():
        if row[0] == pid:
            return row
    sys.exit(f"unknown pid {pid}")


def packet(pid):
    return gzip.open(f"{PACKETS}/{pid}.txt.gz", "rt").read()


def sections(text):
    """Split a 10-K into Items, then cut long Items into pieces of at most SECTION_WORDS words on line breaks."""
    head = re.compile(r"^\s*(?:PART\s+[IV]+\b|ITEM\s+\d{1,2}[A-C]?\b)", re.I)
    blocks, cur = [], []
    for line in text.split("\n"):
        if head.match(line) and len(line) < 200 and sum(len(x.split()) for x in cur) >= MIN_SECTION_WORDS:
            blocks.append(cur)
            cur = []
        cur.append(line)
    blocks.append(cur)
    out = []
    for b in blocks:
        piece, n = [], 0
        for line in b:
            w = len(line.split())
            if n + w > SECTION_WORDS and piece:
                out.append("\n".join(piece))
                piece, n = [], 0
            piece.append(line)
            n += w
        if piece:
            out.append("\n".join(piece))
    return [s for s in out if s.strip()]


# ---------------------------------------------------------------- numbers table (program, no model)
def _ua_env():
    if not os.environ.get("SEC_UA") and os.environ.get("SEC_CONTACT"):
        os.environ["SEC_UA"] = "academic-research " + os.environ["SEC_CONTACT"]


def quarterly(facts, period_end):
    """Quarterly revenue, net income and CFO, and quarter-end receivables and inventory, for the fiscal year ending period_end.
    The fourth quarter is the annual figure minus the first three quarters (cash flow: annual minus nine months)."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    e0 = r7._date(period_end)
    out = defaultdict(dict)
    for item in ("rev", "ni", "cfo", "ar", "inv"):
        for tag in r7.TAGS[item]:
            facts_ = gaap.get(tag, {}).get("units", {}).get("USD", [])
            got = defaultdict(dict)
            for f in facts_:
                end = r7._date(f["end"])
                lag = (e0 - end).days
                if not -5 <= lag <= 300:
                    continue
                q = 4 - round(lag / 91.3)
                if q < 1:
                    continue
                if item in ("ar", "inv"):
                    got["end"][q] = f["val"] / 1e6
                else:
                    days = (end - r7._date(f["start"])).days
                    got[round(days / 91.3)][q] = f["val"] / 1e6  # key: length in quarters
            if not got:
                continue
            if item in ("ar", "inv"):
                out[item] = got["end"]
            elif item == "cfo":
                ytd = {q: got.get(q, {}).get(q) for q in (1, 2, 3, 4)}
                if all(v is not None for v in ytd.values()):
                    out[item] = {1: ytd[1], 2: ytd[2] - ytd[1], 3: ytd[3] - ytd[2], 4: ytd[4] - ytd[3]}
            else:
                three = got.get(1, {})
                fy = got.get(4, {}).get(4)
                if all(q in three for q in (1, 2, 3)) and fy is not None:
                    out[item] = {1: three[1], 2: three[2], 3: three[3], 4: fy - three[1] - three[2] - three[3]}
            if item in out:
                break
    return out


def numbers(args):
    _ua_env()
    pid, name, cik, a0, p0, a1, p1, group, sic = pair_row(args.pid)
    y0 = r7._date(p0).year
    facts = r7.companyfacts(cik)
    v0, _ = r7.doc_values(facts, a0, p0, y0)
    v1, _ = r7.doc_values(facts, a1, p1, y0 - 1)
    years = sorted({c for item in LABELS for c in v0.get(item, {})})[-3:]
    L = [f"NUMBERS TABLE for the fiscal year ending {p0} (computed by program from the XBRL in the 10-K; $ millions)", ""]
    L.append("| Item | " + " | ".join(f"FY{y}" for y in years) + " | Change in latest year |")
    L.append("|---|" + "---|" * (len(years) + 1))
    for item, label in LABELS.items():
        cols = v0.get(item, {})
        if not cols:
            continue
        vals = [cols.get(y) for y in years]
        a, b = cols.get(years[-2]), cols.get(years[-1])
        ch = f"{(b - a) / abs(a):+.1%}" if a not in (None, 0) and b is not None else ""
        L.append(f"| {label} | " + " | ".join("" if v is None else f"{v:,.2f}" for v in vals) + f" | {ch} |")

    feats = {r["pid"]: r for r in __import__("csv").DictReader(open("results/round7/financial_features.csv"))}.get(pid, {})
    if feats:
        L += ["", "Ratios and scores (Beneish M-score: above -1.78 flags possible manipulation; Dechow F-score: above 1.0 "
              "means above-average misstatement risk; ratios near 1 are normal):"]
        for k in ("M", "DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA", "F", "rsst_acc", "ch_rec", "ch_inv",
                  "soft_assets", "ch_cs", "ch_roa", "issue", "cfo_to_ni", "accrual_ratio", "ar_growth_minus_sales_growth"):
            if feats.get(k) not in (None, ""):
                L.append(f"- {k}: {float(feats[k]):.3f}")

    L += ["", f"Prior-year figures: as shown in this 10-K vs as originally reported in the FY{y0 - 1} 10-K "
          "(differences above 0.5% listed; none listed means they agree):"]
    diffs = 0
    for item, label in LABELS.items():
        now, then = v0.get(item, {}).get(y0 - 1), v1.get(item, {}).get(y0 - 1)
        if now is None or then is None or then == 0:
            continue
        if abs(now - then) / abs(then) > 0.005:
            L.append(f"- {label}: {then:,.2f} originally, {now:,.2f} now ({(now - then) / abs(then):+.1%})")
            diffs += 1
    if not diffs:
        L.append("- no differences found in the items compared")

    q = quarterly(facts, p0)
    if q:
        L += ["", f"Quarters of FY{y0} (Q4 = annual minus first three quarters; receivables and inventory at quarter end):",
              "| Item | Q1 | Q2 | Q3 | Q4 | Q4 share of year |", "|---|---|---|---|---|---|"]
        for item in ("rev", "ni", "cfo", "ar", "inv"):
            if item in q:
                vals = [q[item].get(i) for i in (1, 2, 3, 4)]
                share = ""
                if item in ("rev", "ni", "cfo") and None not in vals and sum(vals):
                    share = f"{vals[3] / sum(vals):.1%}"
                L.append(f"| {LABELS[item]} | " + " | ".join("" if v is None else f"{v:,.2f}" for v in vals) + f" | {share} |")

    checks = [r for r in __import__("csv").DictReader(open("results/round7/consistency_checks.csv")) if r["pid"] == pid]
    failed = [r for r in checks if r["status"] != "pass"]
    L += ["", f"Statement consistency checks: {len(checks) - len(failed)} of {len(checks)} passed"]
    for r in failed:
        L.append(f"- {r['check']}: {r['detail']} ({r['status']}; {r['value_a']} vs {r['value_b']})")
    os.makedirs(f"{DATA}/{pid}", exist_ok=True)
    open(f"{DATA}/{pid}/numbers.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- prompts
SYS_READ = """You are an experienced forensic accountant. You are reading ONE section of a company's annual report on
Form 10-K, as part of a team that assesses the risk that the financial statements in this filing are materially
misstated, through fraud or serious accounting errors. Report what in this section bears on that risk:
- accounts and judgments that could be used to misstate results (revenue recognition, receivables, inventory,
  reserves and allowances, capitalized costs, acquisitions and goodwill, related parties, segments, taxes);
- policies or estimates that are unusual, aggressive or changed;
- numbers that do not fit each other or the narrative; large items explained in a single vague sentence;
- weaknesses, restatements, investigations, disputes, auditor or management changes, pressure to meet targets;
- facts that lower the risk.
Do not score the company. Return ONLY a JSON array of at most 12 objects (an empty array if nothing in the section
matters), with keys "account", "finding", "quote" (copied exactly from the section, at most 40 words),
"direction" ("raises risk" or "lowers risk"), "why"."""

SYS_AGG = """You are an experienced forensic accountant. Your team read a company's annual report on Form 10-K section by
section. You receive every section's findings (each with a verbatim quote and a section id) and a numbers table that
a program computed from the filing's XBRL data. Assess the risk that the financial statements in this filing are
materially misstated, through fraud or serious accounting errors.
Work in this order:
1. Form up to 5 specific hypotheses of how the statements could be misstated (which account, which scheme), based on
   the numbers and the findings. Look especially for numbers that move differently from what the business would
   suggest (receivables or inventory growing faster than revenue, profits rising faster than cash flow, a fourth
   quarter out of line, prior-year figures changed without explanation) and for large items explained only briefly.
2. For each hypothesis, list the evidence for and against it from the findings and the numbers, and rate it
   weak, moderate or strong.
3. Give one risk score from 0 to 100 (0 = no concern, 100 = almost certainly misstated). Base it on the evidence, not
   on how many findings were reported: a company with many disclosures is not riskier for that reason.
Return ONLY a JSON object with keys:
"hypotheses": [{"account", "scheme", "evidence_for", "evidence_against", "strength"}],
"risk_score": integer,
"reasons": [{"claim", "quote" (verbatim from a finding, or "" for a number from the table), "source" (section id or
"numbers"), "account"}] (at most 8, most important first)."""


# ---------------------------------------------------------------- arms
def _dir(pid):
    d = f"{RUNS}/{pid}"
    os.makedirs(d, exist_ok=True)
    rp.EMPTY_CWD = os.path.abspath(f"{RUNS}/_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    return d


def set_model(model):
    """Pick the model for the `claude` command line (it reads ANTHROPIC_MODEL); return the tag used in file names."""
    if not model:
        return ""
    os.environ["ANTHROPIC_MODEL"] = model
    return "-" + re.sub(r"^claude-", "", model)


def run_b0(pid, run, tag=""):
    d = _dir(pid)
    system = R7_SYSTEM + "\n\nReturn ONLY a JSON object matching this schema:\n" + json.dumps(RISK_SCHEMA["properties"])
    return rp.call_model(system, packet(pid) + "\n\n" + RISK_TASK, f"{d}/B0{tag}_r{run}.json")


def run_a1(pid, run):
    d = _dir(pid)
    nums_path = f"{DATA}/{pid}/numbers.md"
    if not os.path.exists(nums_path):
        sys.exit(f"build the numbers table first: python -m experiment.edgar_risk.round8 numbers {pid}")
    secs = sections(packet(pid))
    found = []
    for i, s in enumerate(secs, 1):
        sid = f"S{i:02d}"
        res = rp.call_model(SYS_READ, f"SECTION {sid}\n\n{s}", f"{d}/A1_r{run}_read_{sid}.json")
        items = res if isinstance(res, list) else next((v for v in res.values() if isinstance(v, list)), []) if isinstance(res, dict) else []
        for f in items:
            if isinstance(f, dict):
                found.append({"section": sid, **f})
    json.dump({"sections": len(secs), "words": [len(s.split()) for s in secs]}, open(f"{d}/A1_r{run}_sections.json", "w"))
    user = (open(nums_path).read() + "\n\nSECTION FINDINGS\n" + json.dumps(found, indent=0, ensure_ascii=False))
    return rp.call_model(SYS_AGG, user, f"{d}/A1_r{run}_aggregate.json"), found, secs


def quote_check(quote, text):
    norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
    q = norm(quote)
    return bool(q) and q in norm(text)


def run(args):
    tag = set_model(args.model)
    if args.arm == "B0":
        res = run_b0(args.pid, args.run, tag)
        print(json.dumps(res, indent=1, ensure_ascii=False))
    elif args.arm == "A1":
        res, found, secs = run_a1(args.pid, args.run)
        text = packet(args.pid)
        ok = sum(quote_check(f.get("quote", ""), text) for f in found)
        print(f"sections: {len(secs)}; findings: {len(found)}; quotes found verbatim in the 10-K: {ok}/{len(found)}")
        print(json.dumps(res, indent=1, ensure_ascii=False))
    else:
        sys.exit("arms implemented so far: B0, A1")


def batch(args):
    """Run B0 on all 28 filings in parallel."""
    import concurrent.futures as cf
    tag = set_model(args.model)
    pids = [row[0] for row in r7._pairs()]
    with cf.ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(run_b0, pid, args.run, tag): pid for pid in pids}
        for fut in cf.as_completed(futs):
            try:
                print(futs[fut], fut.result().get("risk_score"), flush=True)
            except Exception as e:  # one filing failing should not stop the rest
                print(futs[fut], "failed", repr(e)[:200], flush=True)


def _auc(scores):
    """AUC over all problem x control combinations, with the count of combinations ordered the wrong way."""
    t = [v for k, v in scores.items() if k.endswith("T")]
    c = [v for k, v in scores.items() if k.endswith("C")]
    wins = sum((a > b) + 0.5 * (a == b) for a in t for b in c)
    wrong = sum(a < b for a in t for b in c)
    ties = sum(a == b for a in t for b in c)
    return wins / (len(t) * len(c)), wrong, ties


def evaluate(args):
    """Compare B0 scores for one model with round 7's baseline B."""
    import csv
    import random
    tag = "-" + re.sub(r"^claude-", "", args.model) if args.model else ""
    names = {row[0]: row[1] for row in r7._pairs()}
    old = {r["pid"]: r for r in csv.DictReader(open("results/round7/llm_risk_scores_claude_agent.csv"))}
    rows, new, cost, models = [], {}, 0.0, set()
    for pid in sorted(names):
        f = f"{RUNS}/{pid}/B0{tag}_r{args.run}.json"
        if not os.path.exists(f):
            continue
        rec = json.load(open(f))
        res = rec["parsed"]
        new[pid] = int(res["risk_score"])
        cost += rec.get("cost_usd") or 0
        models.update(rec.get("models") or [])
        rows.append({"pid": pid, "company": names[pid], "group": "problem" if pid.endswith("T") else "control",
                     "score": new[pid], "round7_score": int(old[pid]["risk_score"]),
                     "recognised": res.get("recognised_company"), "knows_later_problems": res.get("knows_later_problems"),
                     "reasons": " | ".join(res.get("main_reasons", []))})
    oldsc = {p: int(old[p]["risk_score"]) for p in new}
    a_new, w_new, t_new = _auc(new)
    a_old, w_old, t_old = _auc(oldsc)
    rng = random.Random(1)
    pairs = sorted({p[:3] for p in new if p[:3] + "T" in new and p[:3] + "C" in new})
    boots = []
    for _ in range(5000):
        smp = [rng.choice(pairs) for _ in pairs]
        sub = {}
        for i, p in enumerate(smp):
            sub[f"{i}T"], sub[f"{i}C"] = new[p + "T"], new[p + "C"]
        boots.append(_auc(sub)[0])
    boots.sort()
    pw = [(new[p + "T"] > new[p + "C"]) - (new[p + "T"] < new[p + "C"]) for p in pairs]
    out = f"results/round8/b0{tag}_r{args.run}"
    with open(out + ".csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    known = {p: v for p, v in new.items() if [r for r in rows if r["pid"] == p][0]["knows_later_problems"]}
    print(f"filings scored: {len(new)}; models reported: {sorted(models)}; cost ${cost:.2f}")
    print(f"AUC {a_new:.3f} (95% bootstrap over pairs {boots[125]:.2f}-{boots[4874]:.2f}); "
          f"wrong-way combinations {w_new} of {len(pairs) ** 2}, ties {t_new}")
    print(f"matched pairs won/tied/lost: {pw.count(1)}/{pw.count(0)}/{pw.count(-1)}")
    print(f"round 7 baseline B on the same filings: AUC {a_old:.3f}; wrong-way {w_old}, ties {t_old}")
    print(f"model says it knows of later problems: problem firms {sum(1 for p in known if p.endswith('T'))}, "
          f"controls {sum(1 for p in known if p.endswith('C'))}")
    print(f"written: {out}.csv")


def show(args):
    d = f"{RUNS}/{args.pid}"
    cost = 0.0
    for f in sorted(os.listdir(d)):
        rec = json.load(open(f"{d}/{f}"))
        if "cost_usd" in rec:
            cost += rec.get("cost_usd") or 0
            print(f, rec.get("models"), rec.get("input_tokens"), rec.get("output_tokens"), rec.get("cost_usd"))
    print(f"total reported cost: ${cost:.2f}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("numbers")
    p.add_argument("pid")
    p.set_defaults(func=numbers)
    p = sub.add_parser("run")
    p.add_argument("arm")
    p.add_argument("pid")
    p.add_argument("--run", type=int, default=1)
    p.add_argument("--model", default="")
    p.set_defaults(func=run)
    p = sub.add_parser("batch")
    p.add_argument("--run", type=int, default=1)
    p.add_argument("--model", default="")
    p.add_argument("--workers", type=int, default=4)
    p.set_defaults(func=batch)
    p = sub.add_parser("eval")
    p.add_argument("--run", type=int, default=1)
    p.add_argument("--model", default="")
    p.set_defaults(func=evaluate)
    p = sub.add_parser("show")
    p.add_argument("pid")
    p.set_defaults(func=show)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
