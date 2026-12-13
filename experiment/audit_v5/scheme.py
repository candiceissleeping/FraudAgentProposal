"""Round 7 (pilot_design.md section 15): score scheme-specific flags and build the judge packet. No model calls.

  python3 -m experiment.audit_v5.scheme <run> <case> [<case> ...]   # all cases of the round at once (peer ranks)
"""
import json
import os
import sys

from experiment.audit_v5.store import ROOT
from experiment.audit_v5.verify import check_claim

# direction in which an indicator value looks worse (more consistent with the scheme)
WORSE = {
    "q4_revenue_share_change_pp": 1, "dso_change_days": 1, "ar_growth_minus_revenue_growth_pp": 1,
    "cfo_to_net_income": -1, "deferred_revenue_change_pct": -1, "dio_change_days": 1, "wip_share_change_pp": 1,
    "gross_margin_change_pp": 1, "capitalized_cost_growth_minus_revenue_growth_pp": 1,
    "interest_on_impaired_to_impaired_pct": 1, "specific_allowance_to_impaired": -1, "allowance_to_npl": -1,
    "provision_to_nco": -1, "oreo_writedown_to_additions": -1, "allowance_to_loans_change_pp": -1,
    "reserve_to_revenue_change_pp": -1, "allowance_to_receivables_change_pp": -1,
    "accruals_to_revenue_change_pp": 1, "reserve_reversal_usd": 1, "claims_without_matching_figures": 1,
    "announced_amount_without_matching_figures_usd": 1, "insider_sales_or_offerings_within_90_days": 1,
    "undisclosed_related_party_links": 1, "sec_letter_figure_mismatches": 1, "segment_margin_gap_pp": 1,
    # round 9, group D (section 17)
    "silent_revisions_count": 1, "reserve_growth_minus_activity_growth_pp": 1, "risk_transfer_contracts_count": 1,
    "q4_charge_or_release_usd": 1,
}
GROUPS = {"v6s": "ABC"}          # rounds 7-8 stay as frozen; later runs add group D


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load_case(case, run):
    d = f"{ROOT}/{case}/runs/{run}"
    led = {r["id"]: r for r in (json.loads(l) for l in open(f"{d}/ledger.jsonl"))} if os.path.exists(f"{d}/ledger.jsonl") else {}
    chk = {i: check_claim(case, r) for i, r in led.items()}
    flags, inds = [], []
    for g in GROUPS.get(run, "ABCD"):
        p = f"{d}/scheme_{g}.json"
        if os.path.exists(p):
            j = json.load(open(p))
            flags += j.get("flags", [])
            inds += j.get("indicators", [])
    for f in flags:
        ok = [i for i in f.get("ledger_ids", []) if chk.get(i, {}).get("status") == "pass"]
        docs = sorted({led[i].get("doc_id") for i in ok if led[i].get("doc_id")})
        amt, pti, ta = (abs(num(f.get(k)) or 0) for k in ("amount_usd", "pretax_income_usd", "total_assets_usd"))
        if pti and (not ta or pti >= 0.005 * ta):
            material = amt >= 0.05 * pti
        else:
            material = bool(ta) and amt >= 0.0025 * ta
        f["verified_ledger_ids"], f["verified_docs"] = ok, docs
        f["corroborated"] = len(docs) >= 2
        f["material"] = material
        f["strong"] = (f["corroborated"] and material and f.get("direction") in ("inflate", "deflate")
                       and f.get("benign_ruled_out") in ("yes", "partly"))
    meta = json.load(open(f"{ROOT}/{case}/store/case.json"))
    return dict(case=case, meta=meta, led=led, chk=chk, flags=flags, inds=inds)


def peer_ranks(cases):
    """rank 1 = most in the scheme's direction, among cases of the same industry group that report the indicator"""
    out = {}
    for c in cases:
        for i in c["inds"]:
            n, v = i.get("name"), num(i.get("value_t"))
            if n in WORSE and v is not None:
                out.setdefault((c["meta"]["industry"], n), []).append((c["case"], v))
    ranks = {}
    for (ind, n), vals in out.items():
        vals.sort(key=lambda cv: -WORSE[n] * cv[1])
        for k, (cs, v) in enumerate(vals, 1):
            ranks[(cs, n)] = (k, len(vals))
    return ranks


def packet(c, ranks):
    m = c["meta"]
    L = [f"# Scheme-specific tests: Company A, fiscal {m['fiscal_year']} ({m['sic_desc']})", "",
         "Built by a program from the scheme-test agents' outputs. A flag is STRONG only if (1) at least two "
         "different documents support it with quotes the program found verbatim, (2) its estimated effect is at "
         "least 5% of pre-tax income (or 0.25% of total assets when pre-tax income is near zero), (3) it states a "
         "direction, and (4) the documents do not support the innocent explanation.", ""]
    for strong in (True, False):
        fl = [f for f in c["flags"] if f["strong"] == strong]
        L.append(f"## {'Strong' if strong else 'Other'} flags ({len(fl)})")
        L.append("")
        for f in fl:
            why = [] if strong else [w for w, ok in (("fewer than two verified documents", f["corroborated"]),
                                                    ("below materiality", f["material"]),
                                                    ("innocent explanation not ruled out",
                                                     f.get("benign_ruled_out") in ("yes", "partly"))) if not ok]
            L.append(f"- [{f.get('id')}] {f.get('scheme')} ({f.get('direction')}): {f.get('flag')}")
            L.append(f"  - estimated effect: {f.get('amount_usd')} USD ({f.get('amount_formula', '')}); pre-tax income "
                     f"{f.get('pretax_income_usd')}, total assets {f.get('total_assets_usd')}")
            L.append(f"  - innocent explanation: {f.get('benign')} (ruled out: {f.get('benign_ruled_out')})")
            if why:
                L.append(f"  - not strong because: {'; '.join(why)}")
            for i in f["verified_ledger_ids"][:4]:
                r = c["led"][i]
                L.append(f"  - {i} {r.get('doc_id')} line {r.get('line')}: \"{r.get('quote')}\"")
        L.append("")
    L += ["## Indicators (peer rank: 1 = most in the direction of the scheme, among the companies of the same "
          "industry group in this study that report it)", "", "| test | indicator | fiscal t | fiscal t-1 | peer rank |",
          "|---|---|---|---|---|"]
    for i in c["inds"]:
        rk = ranks.get((c["case"], i.get("name")))
        L.append(f"| {i.get('test')} | {i.get('name')} | {i.get('value_t')} | {i.get('value_tm1')} | "
                 f"{f'{rk[0]} of {rk[1]}' if rk else '-'} |")
    return "\n".join(L) + "\n"


def main(run, cases):
    cs = [load_case(c, run) for c in cases]
    ranks = peer_ranks(cs)
    for c in cs:
        d = f"{ROOT}/{c['case']}/runs/{run}"
        os.makedirs(f"{d}/judge", exist_ok=True)
        pk = packet(c, ranks)
        open(f"{d}/judge/packet_scheme.md", "w").write(pk)
        if os.path.exists(f"{d}/fscore.json"):                        # round 9: packet with the F-score added
            fs = json.load(open(f"{d}/fscore.json"))
            pk += ("\n## Accounting-ratio model (F-score, Dechow et al. 2011, model 1)\n\n"
                   f"F-score {fs['fscore']:.2f} (1.00 = the average misstatement rate of listed companies; above 1 "
                   "means more risk than average). Inputs (program-computed from quoted figures): "
                   + ", ".join(f"{k} {v:.3f}" for k, v in fs["vars"].items())
                   + (f". Missing inputs set to 0: {', '.join(fs['missing'])}" if fs["missing"] else "") + ".\n")
            open(f"{d}/judge/packet_schemeF.md", "w").write(pk)
        json.dump([{k: f.get(k) for k in ("id", "scheme", "flag", "direction")} for f in c["flags"]],
                  open(f"{d}/scheme_flags.json", "w"), indent=1)         # what the blind matcher reads
        json.dump({"flags": c["flags"], "ranks": {n: list(v) for (cs_, n), v in ranks.items() if cs_ == c["case"]},
                   "ledger_pass": sum(v["status"] == "pass" for v in c["chk"].values()), "ledger_n": len(c["chk"])},
                  open(f"{d}/scheme_scored.json", "w"), indent=1)
        print(c["case"], "flags", len(c["flags"]), "strong", sum(f["strong"] for f in c["flags"]),
              "ledger pass", sum(v["status"] == "pass" for v in c["chk"].values()), "/", len(c["chk"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
