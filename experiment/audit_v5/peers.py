"""Component 2 (pilot_design.md section 21): industry peer norms for the judge. No model calls.

  python3 -m experiment.audit_v5.peers build <peer_case> --cik N --t YYYY   # 10-Ks for fiscal t and t-1 only
  python3 -m experiment.audit_v5.peers table <run_peers> <fraud>:<control>:<p1>,<p2>,<p3> ...
      writes data/audit_v5/<x>/runs/v9/peers_<x>_<y>.md for both orders (x = fraud, x = control)

Peers are the three same-industry (2-digit SIC), same-year firms that the original sample drew for each pair and
never used (edinet-agent-1201 results/fraudus/pilot/key.csv, column peers): never on the AAER list, 10-K of similar
length. Ratios come from the F-score figures (prompts.py fscore), checked against the store by fscore.py.
"""
import argparse
import json
import os
import shutil
import statistics

from experiment.audit_v4 import external as ex
from experiment.audit_v5 import build as b
from experiment.audit_v5.store import ROOT


def build_peer(case, cik, t):
    info, subs = ex.submissions(cik)
    start, T, tk = ex.window(subs, t)
    os.makedirs(f"{ROOT}/{case}/external", exist_ok=True)
    meta = {"case": case, "cik": cik, "company": info["name"], "sic": info["sic"], "sic_desc": info["sic_desc"],
            "fiscal_year": t, "T": T, "tenk_accession": tk["acc"], "role": "peer"}
    json.dump(meta, open(f"{ROOT}/{case}/external/case.json", "w"), indent=1)
    ex.write_csv(f"{ROOT}/{case}/external/manifest.csv", [], ["form", "filed", "acc", "period", "items", "status", "file"])
    out = f"{ROOT}/{case}/annual"
    os.makedirs(out, exist_ok=True)
    rows = []
    for y in (t - 1, t):
        fs = [r for r in subs if r["form"] in ex.ANNUAL and r["period"][:4] == str(y) and r["filed"] <= T]
        if not fs:
            continue
        r = min(fs, key=lambda r: r["filed"])
        docs = ex.filing_docs(cik, r["acc"])
        main = ex.main_doc(docs, r["form"]) or docs[0]
        parts = ["===== FORM 10-K =====\n" + ex.to_text(main["body"], main["filename"])]
        for d in docs:
            if d["type"].startswith("EX-13"):
                parts.append("===== ANNUAL REPORT TO SHAREHOLDERS (EXHIBIT 13) =====\n" + ex.to_text(d["body"], d["filename"]))
        ex.save(f"{out}/FY{y}.txt", "\n\n".join(parts))
        rows.append({"fy": y, "filed": r["filed"], "acc": r["acc"], "period": r["period"], "form": r["form"],
                     "ex21": "\n".join(ex.to_text(d["body"], d["filename"]) for d in docs if d["type"].startswith("EX-21"))})
    shutil.rmtree(f"{ROOT}/{case}/store", ignore_errors=True)
    m = b.build_mapping(case, cik, f"{ex.RAW}/submissions_{cik}.json", rows)
    os.makedirs(f"{ROOT}/{case}/private", exist_ok=True)
    json.dump([{"pattern": p, "replacement": r} for p, r in m], open(f"{ROOT}/{case}/private/mapping.json", "w"), indent=1)
    b.build_store(case, m, rows, T)
    json.dump({"case": case, "fiscal_year": t, "T": T, "sic": info["sic"], "sic_desc": info["sic_desc"],
               "industry": "bank" if int(info["sic"] or 0) // 100 in (60, 61) else "general", "role": "peer"},
              open(f"{ROOT}/{case}/store/case.json", "w"), indent=1)
    print(case, cik, info["sic"], "annual", [r["fy"] for r in rows], "T", T)


RATIOS = [  # key, label, how it can signal overstatement
    ("rsst_acc", "Total accruals / average total assets", "high"),
    ("ch_rec", "Change in receivables / average total assets", "high"),
    ("ch_inv", "Change in inventory / average total assets", "high"),
    ("soft_assets", "Soft assets (not cash, not PP&E) / total assets", "high"),
    ("ch_cs", "Change in cash sales (revenue minus receivable growth), %", "high"),
    ("ch_roa", "Change in return on assets", "low"),
    ("rec_sales", "Receivables / revenue (year t)", "high"),
    ("d_rec_sales", "Change in receivables / revenue from t-1 to t", "high"),
    ("inv_sales", "Inventory / revenue (year t)", "high"),
    ("sales_growth", "Revenue growth t over t-1", "high"),
    ("roa", "Net income / average total assets (year t)", "-"),
    ("leverage", "Total liabilities / total assets (year t)", "-"),
]


def ratios(case, run):
    f = json.load(open(f"{ROOT}/{case}/runs/{run}/fscore.json"))
    from experiment.audit_v5.fscore import load
    v, _ = load(case, run)
    t = f["fy"]
    miss = set(f["missing"])
    out = {}
    deps = {"rsst_acc": ["total_assets", "total_liabilities"], "ch_rec": ["receivables", "total_assets"],
            "ch_inv": ["total_assets"], "soft_assets": ["total_assets", "cash_and_short_term_investments"],
            "ch_cs": ["sales", "receivables"], "ch_roa": ["net_income", "total_assets"]}
    for k, ds in deps.items():
        bad = f"{k}:undefined" in miss or any(f"{d}:{y}" in miss for d in ds for y in (t, t - 1))
        out[k] = None if bad else f["vars"][k]
    g = lambda i, y: v.get((i, y))
    ta, ta0 = g("total_assets", t), g("total_assets", t - 1)
    s, s0 = g("sales", t), g("sales", t - 1)
    r, r0 = g("receivables", t), g("receivables", t - 1)
    inv = g("inventory", t)
    ni, tl = g("net_income", t), g("total_liabilities", t)
    div = lambda a, c: a / c if a is not None and c else None
    out["rec_sales"] = div(r, s)
    out["d_rec_sales"] = (div(r, s) - div(r0, s0)) if div(r, s) is not None and div(r0, s0) is not None else None
    out["inv_sales"] = div(inv, s)
    out["sales_growth"] = (s / s0 - 1) if s is not None and s0 else None
    out["roa"] = div(ni, (ta + ta0) / 2) if ta is not None and ta0 is not None else None
    out["leverage"] = div(tl, ta)
    return out


def fmt(x):
    return "n/a" if x is None else f"{x:.3f}"


def position(x, peers):
    ps = [p for p in peers if p is not None]
    if x is None or not ps:
        return "n/a"
    below = sum(p < x for p in ps)
    if below == len(ps):
        return f"above all {len(ps)} peers"
    if below == 0 and all(p > x for p in ps):
        return f"below all {len(ps)} peers"
    return f"within peer range ({below} of {len(ps)} peers lower)"


def table(run_peers, spec):
    f, c, ps = spec.split(":")
    ps = ps.split(",")
    rf, rc = ratios(f, "v9"), ratios(c, "v9")
    rp = [ratios(p, run_peers) for p in ps]
    for x, y, rx, ry in ((f, c, rf, rc), (c, f, rc, rf)):
        lines = [f"# Industry peer norms for Company X and Company Y (fiscal {json.load(open(f'{ROOT}/{x}/store/case.json'))['fiscal_year']})",
                 "",
                 "Peers: three companies in the same 2-digit SIC industry, same fiscal year, that never faced an SEC "
                 "accounting enforcement action. All figures were copied from the 10-Ks and checked by a program; "
                 "n/a = figure not available.",
                 "",
                 "| Ratio | Company X | Company Y | Peer 1 | Peer 2 | Peer 3 | Peer median | X vs peers | Y vs peers |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for k, label, _ in RATIOS:
            pv = [r[k] for r in rp]
            okp = [p for p in pv if p is not None]
            med = statistics.median(okp) if okp else None
            lines.append(f"| {label} | {fmt(rx[k])} | {fmt(ry[k])} | " + " | ".join(fmt(p) for p in pv) +
                         f" | {fmt(med)} | {position(rx[k], pv)} | {position(ry[k], pv)} |")
        open(f"{ROOT}/{x}/runs/v9/peers_{x}_{y}.md", "w").write("\n".join(lines) + "\n")
    print(spec, "ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--cik", type=int)
    ap.add_argument("--t", type=int)
    a = ap.parse_args()
    if a.cmd == "build":
        build_peer(a.args[0], a.cik, a.t)
    elif a.cmd == "table":
        for s in a.args[1:]:
            table(a.args[0], s)
