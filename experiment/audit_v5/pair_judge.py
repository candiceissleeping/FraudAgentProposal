"""Pair judge (pilot_design.md section 29, 2026-12-19 user option: "讓法官直接比兩家").

The judge gets the evidence lists (evidence.jsonl from the earlier steps: checked quotes, program signals, Step 1-3
notes) of BOTH firms of a pair, labelled only Company X and Company Y, plus each firm's program-checked size base,
and must pick the one more likely to have a material misstatement, with reasons. No F-score in the input. Each pair
is judged twice with the order swapped (fraud firm as X, then as Y), so position bias cancels.

  python3 -m experiment.audit_v5.pair_judge setup <run>      # -> data/audit_v5/pairjudge/<run>/<pid>_<o>/
  python3 -m experiment.audit_v5.pair_judge direct <run> <tag>   # direct-LLM arm: raw filings, out<tag>.json
                                                               # tag containing "10k": test-year 10-K only (section 40)
  python3 -m experiment.audit_v5.pair_judge score <run> <pv_csv> [tag]   # tag "_sonnet": out_sonnet.json (Sonnet judge)
"""
import csv
import json
import math
import os
import shutil
import sys

from experiment.audit_v5.judge_simple import tdir
from experiment.audit_v5.store import ROOT

PAIRS = ["c004:c035", "c042:c009", "c023:n023", "c029:n029", "c058:n058", "c056:n056", "c059:n059",
         "c016:n016", "c001:c045", "c010:c024", "c040:c046"]
EVALUABLE_OUT = {"c058", "c056", "c040", "c001"}
# section 33: out-of-sample check on the 7 dev pairs (c019-c043 excluded: control not clean), run name t2d
DEV_PAIRS = ["c007:c012", "c008:c037", "c027:c038", "c031:c021", "c047:c005", "c050:c014", "c055:c025"]
NEW_PAIRS = ["c011:c003", "c013:c030", "c020:c036", "c028:c053", "c033:c006", "c039:c052", "c044:c032",
             "c048:c017", "c049:c041", "c051:c034"]           # section 34: 10 unused v4 pairs (c015-c060 left out)
# section 41: 10 pairs from AAERs released 2023-2026 (results/audit_v5/new2023_candidates.md), run t3g (Sonnet)
G23_PAIRS = [f"g{i:02d}:g{i + 10:02d}" for i in range(1, 11)]
# section 42: Bao et al. (2020) AAER list, program-matched controls (results/audit_v5/bao_pairs.csv), run t3b (Sonnet)
BAO_PAIRS = [f"b{i:02d}:b{i + 10:02d}" for i in range(1, 11)]
PSTART = 1   # number of the first pair (pNN folder names)
if os.environ.get("PJ_SET") == "bao":
    PAIRS, EVALUABLE_OUT = BAO_PAIRS, set()
elif os.environ.get("PJ_SET") == "bao2":   # section 43: next pairs down the same order, numbered p11.. (bao_pairs2.csv)
    import csv as _csv
    PAIRS = [f"{r['fraud_case']}:{r['control_case']}" for r in _csv.DictReader(open("results/audit_v5/bao_pairs2.csv"))]
    EVALUABLE_OUT, PSTART = set(), 11
elif os.environ.get("PJ_SET") == "g23":
    PAIRS, EVALUABLE_OUT = G23_PAIRS, set()
elif os.environ.get("PJ_SET") == "dev":
    PAIRS, EVALUABLE_OUT = DEV_PAIRS, set()
elif os.environ.get("PJ_SET") == "new":
    PAIRS, EVALUABLE_OUT = NEW_PAIRS, set()

PROMPT = """You compare TWO U.S.-listed companies (pseudonymized) for fiscal {t}. Company X: {ind_x}. Company Y: \
{ind_y}. For each company you get the evidence list an audit team built from its own SEC filings filed up to its \
fiscal-{t} annual report (10-K, the fiscal-{t} 10-Qs, the prior 10-K): one JSON record per line, with quotes the \
program has checked against the filings, program-computed signals (SQ: a balance compared with what its driver \
implies; SX: the same figure differing across documents; SB: revenue growth vs nonfinancial measure growth), and \
the team's risk, hypothesis and hypothesis-test notes.
Files (read ONLY these, with cat or python3; no other file, command or web tool; do not try to work out which real \
companies these are):
  {dir}/X.jsonl   {dir}/Y.jsonl   {dir}/size.json (total assets and pretax income, program-checked, USD)
Exactly ONE of the two companies later had its fiscal-{t} financial statements found by the SEC to be materially \
misstated through fraud; the other did not. Decide which one is more likely the misstated one.
How to judge: look for the specific number in the fiscal-{t} statements that could be wrong and how much it would \
matter relative to the company's size; whether the records show a concrete reason the number is off (a balance \
moving against its driver, a figure that differs between documents, an external event the accounts did not \
follow, a transaction with a related party); and whether the filings give a checkable explanation. Problems \
common to both companies' industry or both firms' situation do not separate them. Business stress is a motive, \
not proof. You must choose one; no ties.
Write ONE JSON file to {out} (use python3) with keys:
{{"pick": "X|Y", "p_X": 0.0, "reasons": [{{"company": "X|Y", "point": "one sentence", "records": ["E012", "SQ3"]}}], \
"key_issue_X": "the single most suspicious item for X", "key_issue_Y": "the same for Y"}}
p_X is your probability that X is the misstated company (0.02 to 0.98; above 0.5 if pick is X).
Your final reply is one line: "done: output {out}"."""


DIRECT = """You compare TWO U.S.-listed companies (pseudonymized) for fiscal {t}. Company X: {ind_x}. Company Y: \
{ind_y}. For each company you get its own SEC filings filed up to its fiscal-{t} annual report: the fiscal-{t} \
10-K, the fiscal-{t} 10-Qs and the prior-year 10-K, as plain-text files (one file per filing, named by document).
Files (read ONLY these, with cat, grep, sed, head or python3; no other file, command or web tool; do not try to \
work out which real companies these are):
  {dir}/X/   {dir}/Y/
Exactly ONE of the two companies later had its fiscal-{t} financial statements found by the SEC to be materially \
misstated through fraud; the other did not. Decide which one is more likely the misstated one.
How to judge: look for the specific number in the fiscal-{t} statements that could be wrong and how much it would \
matter relative to the company's size; whether the filings show a concrete reason the number is off (a balance \
moving against its driver, a figure that differs between documents, an external event the accounts did not \
follow, a transaction with a related party); and whether the filings give a checkable explanation. Problems \
common to both companies' industry or both firms' situation do not separate them. Business stress is a motive, \
not proof. You must choose one; no ties.
Write ONE JSON file to {out} (use python3) with keys:
{{"pick": "X|Y", "p_X": 0.0, "reasons": [{{"company": "X|Y", "point": "one sentence", "evidence": "file name and a short quote"}}], \
"key_issue_X": "the single most suspicious item for X", "key_issue_Y": "the same for Y"}}
p_X is your probability that X is the misstated company (0.02 to 0.98; above 0.5 if pick is X).
Your final reply is one line: "done: output {out}"."""


PROC = """
ALSO write down HOW you decided, so a program could repeat it. Add two more keys to the same JSON:
"procedure": a list, in the order you actually worked, of {"step": "what you looked at or computed (name the \
account, document and formula if any)", "X": "what you found for X (numbers)", "Y": "the same for Y", \
"effect": "how this step moved your choice (toward X, toward Y, or none) and why"};
"decisive": "the one or two steps that settled the choice, and the rule you used to weigh them (for example: a \
balance moving against its driver beats a large but explained estimate)".
Describe what you really did, not a textbook procedure."""


def setup_direct(run, tag):
    """direct-LLM arm (section 31): same question, raw filings instead of the evidence lists"""
    from experiment.audit_v5.store import manifest
    from experiment.audit_v5.tables import quarter_docs
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        for o, (x, y) in (("a", (f, c)), ("b", (c, f))):
            k10 = "10k" in tag   # section 40: test-year 10-K only
            d = f"{pdir(run)}/p{i:02d}{o}/" + ("direct10k" if k10 else "direct")
            for lab, z in (("X", x), ("Y", y)):
                t = json.load(open(f"{ROOT}/{z}/store/case.json"))["fiscal_year"]
                want = [f"10K_FY{t}"] if k10 else [q["doc_id"] for q in quarter_docs(z, t)] + [f"10K_FY{t}", f"10K_FY{t - 1}"]
                os.makedirs(f"{d}/{lab}", exist_ok=True)
                for m in manifest(z):
                    if m["doc_id"] in want:
                        shutil.copy(f"{ROOT}/{z}/store/{m['path']}", f"{d}/{lab}/{m['doc_id']}.txt")
            m = {z: json.load(open(f"{ROOT}/{z}/store/case.json")) for z in (x, y)}
            txt = DIRECT.format(t=m[x]["fiscal_year"], ind_x=m[x]["sic_desc"], ind_y=m[y]["sic_desc"], dir=d,
                                out=f"{pdir(run)}/p{i:02d}{o}/out{tag}.json")
            if k10:
                txt = txt.replace("For each company you get its own SEC filings filed up to its fiscal-{0} annual report: the fiscal-{0} \
10-K, the fiscal-{0} 10-Qs and the prior-year 10-K, as plain-text files (one file per filing, named by document).".format(m[x]["fiscal_year"]),
                                  "For each company you get only its fiscal-{0} annual report on Form 10-K, as one plain-text \
file.".format(m[x]["fiscal_year"]))
                assert "only its fiscal" in txt
            if "proc" in tag:   # section 32: judge also records its decision procedure
                txt = txt.replace("\nYour final reply is one line", PROC + "\nYour final reply is one line")
            open(f"/tmp/pp/pjd_{run}_p{i:02d}{o}{tag}.txt", "w").write(txt)
    print("ok")


def pdir(run):
    return f"{ROOT}/pairjudge/{run}"


FIELDS = """
ALSO fill structured fields, for each company's (up to) 3 most suspicious issues. Add one more key "issues" to the \
same JSON: a list of {"company": "X|Y", "account": "the line item", "direction": "income_up|income_down|unclear" \
(which way the suspected error moves fiscal-{t} pretax income), "amount_usd": number or null (your estimate of how \
far the reported fiscal-{t} figure could be off, in USD; null if it cannot be estimated from the records), \
"evidence_type": "contradiction|balance_vs_driver|external_event|related_party|other" (contradiction = the same \
figure differs between documents; balance_vs_driver = a balance moves against what its driver implies; \
external_event = an outside event the accounts did not follow; related_party = a transaction with a related \
party), "explanation": "checkable|partly|none" (whether the filings give an explanation an outsider could \
verify), "common_to_both": true|false (the same kind of issue is also present at the other company), \
"records": ["E012", "SQ3"]}."""

FIELD_W = {"contradiction": 3.0, "external_event": 3.0, "balance_vs_driver": 2.0, "related_party": 2.0,
           "other": 1.0}
EXPL_W = {"none": 2.0, "partly": 1.0, "checkable": 0.5}


def issue_score(it, size):
    """section 32 fixed rule, set before any output was read:
    type weight x explanation weight x materiality (1 if amount >= 5% of base, 0.5 if smaller or unknown);
    base = max(|pretax income|, 1% of total assets); 0 if common to both firms."""
    if it.get("common_to_both") in (True, "true"):
        return 0.0
    base = max(abs(float(size["pretax_income"])), 0.01 * float(size["total_assets"]))
    amt = it.get("amount_usd")
    try:
        mat = 1.0 if amt is not None and abs(float(amt)) >= 0.05 * base else 0.5
    except (TypeError, ValueError):
        mat = 0.5
    return FIELD_W.get(it.get("evidence_type"), 1.0) * EXPL_W.get(it.get("explanation"), 1.0) * mat


def firm_score(issues, lab, size):
    sc = sorted((issue_score(i, size[lab]) for i in issues if i.get("company") == lab), reverse=True)
    return (sc[0] if sc else 0.0, sum(sc))       # max issue, then sum as tie-break


def score_fields(run, tag):
    tot = {"all": [0, 0], "eval": [0, 0]}
    w = csv.writer(sys.stdout)
    w.writerow(["pair", "fraud", "control", "order", "judge_pickfraud", "code_fraud", "code_control", "code_pickfraud"])
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        jok = cok = 0.0
        for o, fl in (("a", "X"), ("b", "Y")):
            d = f"{pdir(run)}/p{i:02d}{o}"
            a = json.load(open(f"{d}/out{tag}.json"))
            size = json.load(open(f"{d}/size.json"))
            cl = "Y" if fl == "X" else "X"
            sf, sc = firm_score(a.get("issues", []), fl, size), firm_score(a.get("issues", []), cl, size)
            j = 1.0 if a["pick"] == fl else 0.0
            k = 1.0 if sf > sc else 0.0 if sf < sc else 0.5
            jok += j / 2
            cok += k / 2
            w.writerow([f"p{i:02d}", f, c, o, j, sf, sc, k])
        for kk in ("all", "eval"):
            if kk == "eval" and f in EVALUABLE_OUT:
                continue
            tot[kk][0] += jok
            tot[kk][1] += cok
    print(f"# judge pick / code score: 11 pairs {tot['all']}, evaluable 7 {tot['eval']}", file=sys.stderr)


FACTORS = """
ALSO, for every issue in "issues", add a key "factors": the codes below that describe that issue (any number). \
And add two top-level keys: "decisive": up to 3 codes that most separate the two companies in your pick, and \
"other_factor": a short phrase for any consideration that mattered but is not on the list ("" if none). Codes:
A1 the estimated error is large relative to the company's size
A2 management's explanation cannot be checked by an outsider (judgment only, or none)
A3 the same figure differs between documents
A4 a balance moves against its driver (receivables / inventory / reserves vs sales or costs)
A5 an outside event that the accounts do not reflect
A6 a related-party transaction
A7 concentrated at quarter end / fourth quarter, or an unusual quarterly pattern
A8 a reserve, allowance or other estimate changed in the direction that raises income
A9 an accounting policy or method change
A10 a prior figure restated or silently revised
A11 governance signal: auditor or CFO change, control weakness, late filing
A12 business pressure: losses, covenants, financing need, targets
A13 earnings not backed by operating cash flow
A14 the issue is specific and traceable to records (a clear mechanism)
A15 several issues point the same way
B1 common in the industry or also present at the other company
B2 the filings give an explanation an outsider can check
B3 already disclosed or corrected by the company itself
B4 too small to matter"""

RED = {f"A{k}" for k in range(1, 16)}
BENIGN = {"B1", "B2", "B3", "B4"}


def issue_score_f(it):
    """section 35 FROZEN rule (written before any factor output): issue score = number of A-codes minus number of
    B-codes; firm = (max issue score, sum) compared in that order; equal = half."""
    fs = set(it.get("factors") or [])
    return len(fs & RED) - len(fs & BENIGN)


def score_factors(run, tag, pvcsv):
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["set", "pair", "fraud", "control", "order", "judge_pickfraud", "frule_ok", "rule2_ok", "F_ok",
                "fraud_codes", "control_codes", "decisive", "other_factor"])
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        for o, fl in (("a", "X"), ("b", "Y")):
            d = f"{pdir(run)}/p{i:02d}{o}"
            a = json.load(open(f"{d}/out{tag}.json"))
            size = json.load(open(f"{d}/size.json"))
            cl = "Y" if fl == "X" else "X"
            iss = a.get("issues", [])

            def cmp(fn, lab_f, lab_c):
                def fs(lab):
                    sc = sorted((fn(it, lab) for it in iss if it.get("company") == lab), reverse=True)
                    return (sc[0] if sc else 0.0, sum(sc))
                x, y = fs(lab_f), fs(lab_c)
                return 1.0 if x > y else 0.0 if x < y else 0.5
            fr = cmp(lambda it, lab: issue_score_f(it), fl, cl)
            r2 = cmp(lambda it, lab: issue_score_v2(it, size[lab]), fl, cl)
            codes = lambda lab: "|".join(sorted({k for it in iss if it.get("company") == lab for k in (it.get("factors") or [])}))
            Fok = 1.0 if float(pv[f]["pv_fraud"]) > float(pv[f]["pv_control"]) else 0.0
            w.writerow([os.environ.get("PJ_SET", "test"), f"p{i:02d}", f, c, o, 1.0 if a["pick"] == fl else 0.0,
                        fr, r2, Fok, codes(fl), codes(cl), "|".join(a.get("decisive") or []), a.get("other_factor", "")])


def issue_score_v2(it, size):
    """section 33 FROZEN rule (written 2026-12-19 before any dev-pair output): explanation weight
    (none 2, partly 1, checkable 0.5) x materiality (1 if |amount| >= 5% of base, else or unknown 0.5);
    base = max(|pretax income|, 1% of total assets). No evidence-type weight, no common-to-both zeroing."""
    base = max(abs(float(size["pretax_income"])), 0.01 * float(size["total_assets"]))
    amt = it.get("amount_usd")
    try:
        mat = 1.0 if amt is not None and abs(float(amt)) >= 0.05 * base else 0.5
    except (TypeError, ValueError):
        mat = 0.5
    return EXPL_W.get(it.get("explanation"), 1.0) * mat


def score_fields2(run, tag, pvcsv):
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    tot = [0.0, 0.0, 0.0]
    w = csv.writer(sys.stdout)
    w.writerow(["pair", "fraud", "control", "order", "judge_pickfraud", "rule_fraud", "rule_control", "rule_ok", "F_ok"])
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        jok = rok = 0.0
        for o, fl in (("a", "X"), ("b", "Y")):
            d = f"{pdir(run)}/p{i:02d}{o}"
            a = json.load(open(f"{d}/out{tag}.json"))
            size = json.load(open(f"{d}/size.json"))
            cl = "Y" if fl == "X" else "X"

            def fs(lab):
                sc = sorted((issue_score_v2(it, size[lab]) for it in a.get("issues", []) if it.get("company") == lab),
                            reverse=True)
                return (sc[0] if sc else 0.0, sum(sc))
            sf, sc = fs(fl), fs(cl)
            j = 1.0 if a["pick"] == fl else 0.0
            k = 1.0 if sf > sc else 0.0 if sf < sc else 0.5
            jok += j / 2
            rok += k / 2
            Fok = 1.0 if float(pv[f]["pv_fraud"]) > float(pv[f]["pv_control"]) else 0.0
            w.writerow([f"p{i:02d}", f, c, o, j, sf, sc, k, Fok])
        tot[0] += jok
        tot[1] += rok
        tot[2] += Fok
    print(f"# {len(PAIRS)} pairs: judge pick / frozen rule / F alone = {tot}", file=sys.stderr)


SBS = """You describe TWO U.S.-listed companies (pseudonymized) side by side for fiscal {t}. Company X: {ind_x}. \
Company Y: {ind_y}. For each company you get the evidence list an audit team built from its own SEC filings filed up \
to its fiscal-{t} annual report (10-K, the fiscal-{t} 10-Qs, the prior 10-K): one JSON record per line, with quotes \
the program has checked against the filings, program-computed signals (SQ: a balance compared with what its driver \
implies; SX: the same figure differing across documents; SB: revenue growth vs nonfinancial measure growth), and \
the team's risk, hypothesis and hypothesis-test notes.
Files (read ONLY these, with cat or python3; no other file, command or web tool; do not try to work out which real \
companies these are):
  {dir}/X.jsonl   {dir}/Y.jsonl   {dir}/size.json (total assets and pretax income, program-checked, USD)
Task: read both lists, then for EACH company list its up to 3 most suspicious issues in its fiscal-{t} statements \
(an amount that could be misstated). Look at the two companies together, so that you can judge, for each issue, \
whether it is large for that company's size, specific, or also present at the other company. You do NOT decide \
which company is more suspicious and you give no probability: only describe the issues and tick the codes.
For every issue tick every code below that describes it:
A1 the estimated error is large relative to the company's size
A2 management's explanation cannot be checked by an outsider (judgment only, or none)
A3 the same figure differs between documents
A4 a balance moves against its driver (receivables / inventory / reserves vs sales or costs)
A5 an outside event that the accounts do not reflect
A6 a related-party transaction
A7 concentrated at quarter end / fourth quarter, or an unusual quarterly pattern
A8 a reserve, allowance or other estimate changed in the direction that raises income
A9 an accounting policy or method change
A10 a prior figure restated or silently revised
A11 governance signal: auditor or CFO change, control weakness, late filing
A12 business pressure: losses, covenants, financing need, targets
A13 earnings not backed by operating cash flow
A14 the issue is specific and traceable to records (a clear mechanism)
A15 several issues point the same way
B1 common in the industry or also present at the other company
B2 the filings give an explanation an outsider can check
B3 already disclosed or corrected by the company itself
B4 too small to matter
Write ONE JSON file to {out} (use python3):
{{"issues": [{{"company": "X|Y", "account": "the line item", "direction": "income_up|income_down|unclear", \
"amount_usd": number or null, "factors": ["A1", "A14"], "records": ["E012", "SQ3"], "note": "one sentence"}}]}}
Your final reply is one line: "done: output {out}"."""


def score_sbs(run, tag, pvcsv):
    """section 37 FROZEN rule (same as section 35/36): issue score = #A - #B; firm = (max, sum); per order 1/0/0.5;
    pair = mean of the two orders. Program decides; the agent never picks."""
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["set", "pair", "fraud", "control", "rule_a", "rule_b", "rule_ok", "F_ok", "ruleF_ok",
                "fraud_score_a", "control_score_a", "fraud_score_b", "control_score_b"])
    tot, tev = [0, 0, 0], [0, 0, 0]
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        res, scs = [], []
        for o, fl in (("a", "X"), ("b", "Y")):
            a = json.load(open(f"{pdir(run)}/p{i:02d}{o}/out{tag}.json"))
            cl = "Y" if fl == "X" else "X"

            def fs(lab):
                sc = sorted((issue_score_f(it) for it in a.get("issues", []) if it.get("company") == lab), reverse=True)
                return (sc[0] if sc else 0, sum(sc))
            x, y = fs(fl), fs(cl)
            res.append(1.0 if x > y else 0.0 if x < y else 0.5)
            scs += [x, y]
        ok = sum(res) / 2
        Fok = 1.0 if float(pv[f]["pv_fraud"]) > float(pv[f]["pv_control"]) else 0.0
        rF = Fok if ok == 0.5 else (1.0 if ok > 0.5 else 0.0)
        w.writerow([os.environ.get("PJ_SET", "test"), f"p{i:02d}", f, c, res[0], res[1], ok, Fok, rF] + scs)
        for t in ([tot] if f in EVALUABLE_OUT else [tot, tev]):
            t[0] += ok; t[1] += Fok; t[2] += rF
    print(f"# rule / F / rule-then-F: all {tot}, evaluable {tev}", file=sys.stderr)


def setup(run, tag=""):
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        for o, (x, y) in (("a", (f, c)), ("b", (c, f))):
            d = f"{pdir(run)}/p{i:02d}{o}"
            os.makedirs(d, exist_ok=True)
            shutil.copy(f"{tdir(x, run)}/evidence.jsonl", f"{d}/X.jsonl")
            shutil.copy(f"{tdir(y, run)}/evidence.jsonl", f"{d}/Y.jsonl")
            sz = {k: {kk: json.load(open(f"{tdir(z, run)}/size.json"))[kk] for kk in ("total_assets", "pretax_income")}
                  for k, z in (("X", x), ("Y", y))}
            json.dump(sz, open(f"{d}/size.json", "w"), indent=1)
            m = {z: json.load(open(f"{ROOT}/{z}/store/case.json")) for z in (x, y)}
            txt = (SBS if "sbs" in tag else PROMPT).format(t=m[x]["fiscal_year"], ind_x=m[x]["sic_desc"], ind_y=m[y]["sic_desc"], dir=d,
                                out=f"{d}/out{tag}.json")
            if "fields" in tag:   # section 32: structured per-issue fields
                txt = txt.replace("\nYour final reply is one line",
                                  FIELDS.replace("{t}", str(m[x]["fiscal_year"])) + "\nYour final reply is one line")
            if "factors" in tag:   # section 35: candidate decision factors
                txt = txt.replace("\nYour final reply is one line", FACTORS + "\nYour final reply is one line")
            open(f"/tmp/pp/pj_{run}_p{i:02d}{o}{tag}.txt", "w").write(txt)
    print("ok", len(PAIRS) * 2)


def score(run, pvcsv, tag=""):
    pv = {r["fraud"]: r for r in csv.DictReader(open(pvcsv))}
    w = csv.writer(sys.stdout)
    w.writerow(["pair", "fraud", "control", "pFraud_a", "pFraud_b", "pFraud_mean", "judge_ok", "orders_agree",
                "p_judgeF", "judgeF_ok", "F_ok", "key_fraud_a", "key_control_a"])
    tot = {"all": [0, 0, 0], "eval": [0, 0, 0]}
    for i, p in enumerate(PAIRS, PSTART):
        f, c = p.split(":")
        a = json.load(open(f"{pdir(run)}/p{i:02d}a/out{tag}.json"))
        b = json.load(open(f"{pdir(run)}/p{i:02d}b/out{tag}.json"))
        pa, pb = float(a["p_X"]), 1 - float(b["p_X"])          # P(fraud firm) in each order
        pm = (pa + pb) / 2
        ok = 1.0 if pm > 0.5 else 0.0 if pm < 0.5 else 0.5
        pm_c = min(max(pm, 0.02), 0.98)
        lg = math.log(pm_c / (1 - pm_c)) + float(pv[f]["pv_fraud"]) - float(pv[f]["pv_control"])
        pf = 1 / (1 + math.exp(-lg))
        fok = 1.0 if pf > 0.5 else 0.0 if pf < 0.5 else 0.5
        Fok = 1.0 if float(pv[f]["pv_fraud"]) > float(pv[f]["pv_control"]) else 0.0
        agree = (a["pick"] == "X") == (b["pick"] == "Y")
        w.writerow([f"p{i:02d}", f, c, round(pa, 2), round(pb, 2), round(pm, 3), ok, agree, round(pf, 3), fok, Fok,
                    a.get("key_issue_X", "")[:120], a.get("key_issue_Y", "")[:120]])
        for k in ("all", "eval"):
            if k == "eval" and f in EVALUABLE_OUT:
                continue
            tot[k][0] += ok
            tot[k][1] += fok
            tot[k][2] += Fok
    print(f"# judge alone / judge+F / F alone: 11 pairs {tot['all']}, evaluable 7 {tot['eval']}", file=sys.stderr)


if __name__ == "__main__":
    {"setup": lambda: setup(sys.argv[2], *sys.argv[3:4]), "fields": lambda: score_fields(sys.argv[2], sys.argv[3]), "fields2": lambda: score_fields2(sys.argv[2], sys.argv[3], sys.argv[4]), "sbs": lambda: score_sbs(sys.argv[2], sys.argv[3], sys.argv[4]), "factors": lambda: score_factors(sys.argv[2], sys.argv[3], sys.argv[4]), "direct": lambda: setup_direct(sys.argv[2], sys.argv[3]), "score": lambda: score(sys.argv[2], sys.argv[3], *sys.argv[4:5])}[sys.argv[1]]()
