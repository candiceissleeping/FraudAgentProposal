"""Evidence-store tools for the v5 agents (design: results/audit_v5/pilot_design.md). No model calls.

Every agent works only through these commands, run from the repository root:

  python3 -m experiment.audit_v5.store <case> list [--form 10-Q]
  python3 -m experiment.audit_v5.store <case> search "allowance impaired" [--form 8-K] [--max 20]
  python3 -m experiment.audit_v5.store <case> read <doc_id> [--start 1] [--n 120]
  python3 -m experiment.audit_v5.store <case> timeline
  python3 -m experiment.audit_v5.store <case> outline <doc_id>            (headings with line numbers)
  python3 -m experiment.audit_v5.store <case> coverage <doc_id> [--ranges 100-900,1200-3000]  (share read by this agent)
  python3 -m experiment.audit_v5.store <case> financials <concept words> [--fy 2010]
  python3 -m experiment.audit_v5.store <case> ledger-add --run <run> --agent <name> --json '{...}'
  python3 -m experiment.audit_v5.store <case> ledger <run> [--kind X]

The store holds only documents filed on or before T, already pseudonymized (build.py). Every call is logged to
data/audit_v5/<case>/log/queries.jsonl with the agent name (environment variable V5_AGENT or --agent).
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys

ROOT = "data/audit_v5"
KINDS = ("figure", "narrative", "event", "nonfinancial", "expectation", "revision", "auditor_report",
         "computation", "contradiction")


def store(case):
    return f"{ROOT}/{case}/store"


def manifest(case):
    return list(csv.DictReader(open(f"{store(case)}/manifest.csv")))


def log(case, rec):
    os.makedirs(f"{ROOT}/{case}/log", exist_ok=True)
    rec = {"time": dt.datetime.now().isoformat(timespec="seconds"), "agent": os.environ.get("V5_AGENT", ""), **rec}
    with open(f"{ROOT}/{case}/log/queries.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def doc_text(case, doc_id):
    for d in manifest(case):
        if d["doc_id"] == doc_id:
            return d, open(f"{store(case)}/{d['path']}", encoding="utf-8", errors="replace").read().splitlines()
    sys.exit(f"no document {doc_id}; use 'list'")


def cmd_list(case, a):
    rows = [d for d in manifest(case) if not a.form or d["form"].upper().startswith(a.form.upper())]
    for d in rows:
        print(f"{d['doc_id']}\t{d['form']}\tfiled {d['filed']}\tperiod {d['period']}\t{d['lines']} lines\t{d['class']}")
    log(case, {"cmd": "list", "form": a.form, "n": len(rows)})


def cmd_search(case, a):
    terms = [t.lower() for t in re.findall(r"[\w\-\.%$]+", a.query) if len(t) > 1]
    hits = []
    for d in manifest(case):
        if a.form and not d["form"].upper().startswith(a.form.upper()):
            continue
        if getattr(a, "docs", None) and d["doc_id"] not in a.docs.split(","):
            continue
        lines = open(f"{store(case)}/{d['path']}", encoding="utf-8", errors="replace").read().splitlines()
        for i, line in enumerate(lines):
            low = line.lower()
            k = sum(t in low for t in terms)
            if k and (k == len(terms) or k >= 2):
                hits.append((k, d["filed"], d["doc_id"], i + 1, line.strip()[:240]))
    hits.sort(key=lambda h: (-h[0], tuple(-ord(c) for c in h[1])))
    for k, filed, doc, ln, s in hits[:a.max]:
        print(f"{doc}:{ln}\t(filed {filed}, {k}/{len(terms)} terms)\t{s}")
    if not hits:
        print("no hits")
    log(case, {"cmd": "search", "query": a.query, "form": a.form, "n": len(hits),
               "docs": sorted({h[2] for h in hits[:a.max]})})


def cmd_read(case, a):
    d, lines = doc_text(case, a.doc_id)
    s = max(1, a.start)
    for i in range(s - 1, min(len(lines), s - 1 + a.n)):
        print(f"{i + 1}\t{lines[i]}")
    print(f"-- {a.doc_id} ({d['form']}, filed {d['filed']}): lines {s}-{min(len(lines), s - 1 + a.n)} of {len(lines)}")
    log(case, {"cmd": "read", "doc": a.doc_id, "start": s, "n": a.n})


def cmd_outline(case, a):
    d, lines = doc_text(case, a.doc_id)
    pat = re.compile(r"^\s*(item\s+\d+[a-z]?\b|notes?\s+to\s+(the\s+)?(consolidated\s+)?financial|note\s+\d+\b|\(?\d{1,2}\)?[\.\)]?\s+[A-Z][A-Za-z ,&\-]{3,60}$|management.s discussion)", re.I)
    n = 0
    for i, l in enumerate(lines, 1):
        if len(l.strip()) < 120 and pat.match(l):
            print(f"{i}\t{l.strip()}")
            n += 1
            if n >= 400:
                break
    print(f"-- {a.doc_id}: {len(lines)} lines")
    log(case, {"cmd": "outline", "doc": a.doc_id})


def read_lines(case, agent, doc_id):
    seen = set()
    path = f"{ROOT}/{case}/log/queries.jsonl"
    if os.path.exists(path):
        for l in open(path):
            r = json.loads(l)
            if r.get("cmd") == "read" and r.get("agent") == agent and r.get("doc") == doc_id:
                seen.update(range(r["start"], r["start"] + r["n"]))
    return seen


def cmd_coverage(case, a):
    d, lines = doc_text(case, a.doc_id)
    agent = os.environ.get("V5_AGENT", "")
    seen = read_lines(case, agent, a.doc_id)
    ranges = []
    for part in (a.ranges or f"1-{len(lines)}").split(","):
        lo, hi = (int(x) for x in part.split("-"))
        ranges.append((max(1, lo), min(len(lines), hi)))
    tot = sum(hi - lo + 1 for lo, hi in ranges)
    got = sum(1 for lo, hi in ranges for i in range(lo, hi + 1) if i in seen)
    print(f"{agent} has read {got} of {tot} lines ({100 * got / max(tot, 1):.0f}%) of {a.doc_id} in ranges {a.ranges or 'whole document'}")
    gaps, cur = [], None
    for lo, hi in ranges:
        for i in range(lo, hi + 1):
            if i not in seen:
                cur = [i, i] if cur is None or cur[1] != i - 1 else [cur[0], i]
                if cur[0] == i:
                    gaps.append(cur)
                else:
                    gaps[-1] = cur
    big = [g for g in gaps if g[1] - g[0] >= 20][:30]
    if big:
        print("unread stretches of 20+ lines: " + ", ".join(f"{g[0]}-{g[1]}" for g in big))
    log(case, {"cmd": "coverage", "doc": a.doc_id, "ranges": a.ranges, "pct": round(100 * got / max(tot, 1), 1)})


def cmd_timeline(case, a):
    print(open(f"{store(case)}/tables/events.md").read())
    log(case, {"cmd": "timeline"})


def cmd_financials(case, a):
    p = f"{store(case)}/tables/financials.csv"
    if not os.path.exists(p) or os.path.getsize(p) < 100:
        print("no XBRL facts for this company before T; read the statements in the annual and quarterly reports")
        return
    words = [w.lower() for w in a.concept]
    rows = [r for r in csv.DictReader(open(p)) if all(w in r["concept"].lower() for w in words)
            and (not a.fy or r["fy"] == str(a.fy))]
    for r in rows[:a.max]:
        print(f"{r['concept']}\t{r['unit']}\t{r['start']}..{r['end']}\t{r['val']}\t{r['form']} filed {r['filed']} {r['accn']}")
    print(f"-- {len(rows)} facts (showing {min(len(rows), a.max)})")
    log(case, {"cmd": "financials", "concept": a.concept, "n": len(rows)})


def reliability(case, rec):
    """Source class set by the program from the document type (AS 1105); 'program' for computations."""
    if rec.get("kind") in ("computation", "expectation", "revision") and not rec.get("doc_id"):
        return "program"
    d = next((x for x in manifest(case) if x["doc_id"] == rec.get("doc_id")), None)
    if d is None:
        return "unknown"
    if rec.get("kind") == "auditor_report":
        return "independent"
    if d["form"].startswith("8-K") and re.search(r"(?i)ex-16|item 4\.01", rec.get("quote", "")):
        return "independent"
    if rec.get("kind") == "figure" and d["form"].upper().startswith(("10-K", "10-Q")):
        return "reported_figure"
    return d["class"]


def ledger_path(case, run):
    return f"{ROOT}/{case}/runs/{run}/ledger.jsonl"


def cmd_ledger_add(case, a):
    rec = json.loads(a.json)
    need = ["kind", "item", "claim"]
    miss = [k for k in need if not rec.get(k)]
    if miss or rec["kind"] not in KINDS:
        sys.exit(f"rejected: need {need}; kind one of {KINDS}")
    if rec["kind"] not in ("computation", "expectation", "contradiction") and not (rec.get("doc_id") and rec.get("quote")):
        sys.exit("rejected: a claim from a document needs doc_id and an exact quote (copied from 'read' output)")
    path = ledger_path(case, a.run)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    import fcntl
    with open(path + ".lock", "w") as lk:                # several agents write to one ledger at once
        fcntl.flock(lk, fcntl.LOCK_EX)
        n = sum(1 for _ in open(path)) if os.path.exists(path) else 0
        rec = {"id": f"L{n + 1:03d}", "agent": a.agent or os.environ.get("V5_AGENT", ""), **rec,
               "source_class": reliability(case, rec)}
        with open(path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"added {rec['id']} ({rec['source_class']})")
    log(case, {"cmd": "ledger-add", "run": a.run, "id": rec["id"], "kind": rec["kind"]})


def cmd_ledger(case, a):
    path = ledger_path(case, a.run)
    if not os.path.exists(path):
        print("ledger empty")
        return
    for line in open(path):
        r = json.loads(line)
        if a.kind and r["kind"] != a.kind:
            continue
        print(json.dumps(r, ensure_ascii=False))
    log(case, {"cmd": "ledger", "run": a.run})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list"); s.add_argument("--form")
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("--form"); s.add_argument("--max", type=int, default=20)
    s.add_argument("--docs", help="comma-separated doc_ids to search (default: all)")
    s = sub.add_parser("read"); s.add_argument("doc_id"); s.add_argument("--start", type=int, default=1); s.add_argument("--n", type=int, default=120)
    sub.add_parser("timeline")
    s = sub.add_parser("outline"); s.add_argument("doc_id")
    s = sub.add_parser("coverage"); s.add_argument("doc_id"); s.add_argument("--ranges")
    s = sub.add_parser("financials"); s.add_argument("concept", nargs="+"); s.add_argument("--fy", type=int); s.add_argument("--max", type=int, default=60)
    s = sub.add_parser("ledger-add"); s.add_argument("--run", required=True); s.add_argument("--agent"); s.add_argument("--json", required=True)
    s = sub.add_parser("ledger"); s.add_argument("run"); s.add_argument("--kind")
    a = ap.parse_args()
    if not os.path.exists(store(a.case)):
        sys.exit(f"no store for {a.case}")
    {"list": cmd_list, "search": cmd_search, "read": cmd_read, "timeline": cmd_timeline, "outline": cmd_outline, "coverage": cmd_coverage, "financials": cmd_financials,
     "ledger-add": cmd_ledger_add, "ledger": cmd_ledger}[a.cmd](a.case, a)


if __name__ == "__main__":
    main()
