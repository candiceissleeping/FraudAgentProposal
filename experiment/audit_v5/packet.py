"""Judge input for each pilot arm (design: results/audit_v5/pilot_design.md). No model calls.

  python3 -m experiment.audit_v5.packet <case> <run> <variant>

Variants (each changes one thing relative to 'full'):
  full          verified ledger (claims that pass the program check, plus program computations) + contradictions
  no_verify     every ledger claim, check results hidden
  no_brazel     full, without the non-financial-measure agent's claims and contradictions that use them
  no_reconcile  full, without the contradiction list
  order_flip    full, with the analysis agent's claims replaced by those of the narrative-first analysis run
  no_ach        same packet as full; the judge prompt omits ACH (the packet is identical)
"""
import json
import os
import sys

from experiment.audit_v5.store import ROOT

VARIANTS = ("full", "no_verify", "no_brazel", "no_reconcile", "order_flip", "no_ach")


def load(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def build(case, run, variant):
    d = f"{ROOT}/{case}/runs/{run}"
    ledger = load(f"{d}/ledger.jsonl")
    if variant == "order_flip":
        flip = [r for r in load(f"{ROOT}/{case}/runs/{run}_flip/ledger.jsonl") if r.get("agent") == "analysis"]
        ledger = [r for r in ledger if r.get("agent") != "analysis"] + flip
    ver = {}
    if os.path.exists(f"{d}/verify.json"):
        ver = {c["id"]: c["status"] for c in json.load(open(f"{d}/verify.json"))["claims"]}
    vllm = {}
    if os.path.exists(f"{d}/verify_llm.json"):
        vllm = {c["id"]: c["support"] for c in json.load(open(f"{d}/verify_llm.json")).get("claims", [])}
    contra = [r for r in ledger if r["kind"] == "contradiction"]
    claims = [r for r in ledger if r["kind"] != "contradiction"]
    if variant != "no_verify":
        keep = lambda r: ver.get(r["id"], "pass") in ("pass", "program") and vllm.get(r["id"], "yes") != "no"
        if variant == "order_flip":                      # flip claims were not checked by the LLM; program check only
            keep = lambda r: r.get("agent") == "analysis" or (ver.get(r["id"], "pass") in ("pass", "program")
                                                                and vllm.get(r["id"], "yes") != "no")
        claims = [r for r in claims if keep(r)]
    if variant == "no_brazel":
        claims = [r for r in claims if r.get("agent") != "nonfinancial"]
    ids = {r["id"] for r in claims}
    contra = [c for c in contra if all(x in ids for x in c.get("links", []))]
    if variant == "no_reconcile":
        contra = []
    hyp = json.load(open(f"{d}/S1_risk.json")) if os.path.exists(f"{d}/S1_risk.json") else {}
    out = [f"# Evidence packet: {case}, arm {variant}", "",
           "Company names, people and places are pseudonymized. Every claim below was recorded by an earlier step "
           "from the company's public filings dated on or before the fiscal-year annual report (or computed by a "
           "program). source_class: 'independent' = not controlled by management (SEC staff letters, auditor's "
           "report, Form 4, late-filing facts); 'reported_figure' = an amount in the financial statements; "
           "'management' = management's own narrative; 'program' = computed by a program from the filings.", "",
           "## Risk-assessment hypotheses", "", json.dumps(hyp.get("hypotheses", []), ensure_ascii=False, indent=1), "",
           f"## Claims ({len(claims)})", ""]
    for r in claims:
        q = (r.get("quote") or "")[:300]
        out.append(f"- {r['id']} [{r['kind']}; {r['source_class']}; {r.get('doc_id', '')}] {r['item']}: {r['claim']}"
                   + (f" | value: {r['value']}" if r.get("value") not in (None, "") else "")
                   + (f" | quote: \"{q}\"" if q else ""))
    out += ["", f"## Contradictions found across documents ({len(contra)})", ""]
    for c in contra:
        out.append(f"- {c['id']} links {', '.join(c.get('links', []))} [{c.get('type', '')}]: {c['claim']}")
    os.makedirs(f"{d}/judge", exist_ok=True)
    p = f"{d}/judge/packet_{variant}.md"
    open(p, "w").write("\n".join(out) + "\n")
    print(p, len(claims), "claims", len(contra), "contradictions")


if __name__ == "__main__":
    case, run = sys.argv[1], sys.argv[2]
    for v in (sys.argv[3:] or VARIANTS):
        build(case, run, v)
