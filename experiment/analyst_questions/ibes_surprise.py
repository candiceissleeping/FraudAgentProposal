"""Turn an IBES Surprise History export into a short point-in-time note per target call.

Usage: python ibes_surprise.py <ibes_csv> <data_dir>
Writes <data_dir>/ibes/<SYMBOL>.txt and <data_dir>/ibes/table.csv. The IBES file is licensed data: keep it
and the outputs out of git.

IBES levels are restated for later stock splits, so the note gives only the percentage gap and the gap in
standard deviations of analysts' estimates, never the level. One OFTIC can map to several IBES tickers
(foreign listings); the right one is the US firm whose announcement is within a day of the call.
"""
import collections
import csv
import datetime as dt
import json
import os
import sys

NAMES = {"EPS": "Earnings per share", "SAL": "Revenue"}


def day(s):
    return dt.date.fromisoformat(s[:10])


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


def describe(row):
    actual, mean, sue = num(row["actual"]), num(row["surpmean"]), num(row["suescore"])
    gap = actual - mean
    word = "above" if gap > 0 else "below" if gap < 0 else "in line with"
    pct = f"{abs(gap) / abs(mean) * 100:.1f}% " if abs(mean) >= 0.10 and gap else ""
    sd = f" ({abs(sue):.1f} standard deviations of analysts' estimates)" if sue is not None and gap else ""
    return f"{pct}{word} the analyst consensus{sd}", (gap / abs(mean) * 100 if abs(mean) >= 0.10 else None), sue


def main(ibes_csv, data_dir):
    rows = [{k.lower(): v for k, v in r.items()} for r in csv.DictReader(open(ibes_csv))]
    by = collections.defaultdict(list)
    for r in rows:
        if r["fiscalp"] == "QTR" and r.get("usfirm", "1") == "1":
            by[(r["oftic"], r["measure"])].append(r)
    out_dir = os.path.join(data_dir, "ibes")
    os.makedirs(out_dir, exist_ok=True)
    table = []
    for t in json.load(open(os.path.join(data_dir, "targets.json")))["targets"]:
        sym, call = t["symbol"], day(t["date"])
        lines, rec = [], {"symbol": sym, "call_date": t["date"]}
        for m in ("EPS", "SAL"):
            now = [r for r in by[(sym, m)] if abs((day(r["anndats"]) - call).days) <= 1]
            if not now:
                lines.append(f"{NAMES[m]}: no consensus record for this quarter.")
                continue
            text, pct, sue = describe(now[0])
            lines.append(f"{NAMES[m]} this quarter: {text}.")
            rec[m + "_pct"], rec[m + "_sue"] = pct, sue
            if m == "EPS":
                ticker = now[0]["ticker"]
                prior = sorted((r for r in by[(sym, m)] if r["ticker"] == ticker and day(r["anndats"]) < call
                                - dt.timedelta(days=30)), key=lambda r: r["anndats"])[-4:]
                marks = ["above" if num(r["actual"]) > num(r["surpmean"]) else
                         "below" if num(r["actual"]) < num(r["surpmean"]) else "in line" for r in prior]
                if marks:
                    lines.append(f"Earnings per share versus consensus in the previous {len(marks)} quarters, "
                                 f"oldest first: {', '.join(marks)}.")
                rec["EPS_prior"] = "/".join(w[0].upper() for w in marks)
        open(os.path.join(out_dir, sym + ".txt"), "w").write("\n".join(lines) + "\n")
        table.append(rec)
    cols = ["symbol", "call_date", "EPS_pct", "EPS_sue", "EPS_prior", "SAL_pct", "SAL_sue"]
    with open(os.path.join(out_dir, "table.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for rec in table:
            w.writerow({c: (f"{rec[c]:.2f}" if isinstance(rec.get(c), float) else rec.get(c, "")) for c in cols})
    print(f"wrote {len(table)} notes to {out_dir}")


if __name__ == "__main__":
    main(*sys.argv[1:])
