"""Audit agent v5, pilot: build the per-case evidence store (design: results/audit_v5/pilot_design.md). No model calls.

  SEC_UA="<name> <contact email>" python -m experiment.audit_v5.build c004 --cik 99771 --t 2010

Steps
  1. external filings filed on or before T (10-Q, 8-K, NT, DEF 14A, Form 4, SEC letters, 10-K/A), by the v4 program
     (experiment/audit_v4/external.py), written to data/audit_v5/<case>/external/ (full text, not committed)
  2. the original annual reports for fiscal years t-4 .. t, filed on or before T (main document and EX-13)
  3. XBRL company facts, keeping only facts whose filing date is on or before T (financials.csv)
  4. consistent pseudonymization of every text file with one mapping per case, written to
     data/audit_v5/<case>/store/ ; the mapping stays in data/audit_v5/<case>/private/ (never shown to an agent)
  5. store/manifest.csv: one row per document: doc_id, form, filed, period, path, source class

T is the EDGAR filing date of the original fiscal-year-t 10-K. Nothing filed after T enters the store.
"""
import argparse
import csv
import json
import os
import re
import sys

from experiment.audit_v4 import external as ex

ROOT = "data/audit_v5"
ex.ROOT = ROOT
ex.RAW = f"{ROOT}/raw"

SUFFIXES = r"(?:,?\s+(?:INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|LLC|PLC|N\.?A\.?|BANCSHARES|BANCORP|HOLDINGS?)\.?)*"


# ---------------------------------------------------------------- downloads
def annual_reports(case, cik, t, subs, T):
    out = f"{ROOT}/{case}/annual"
    os.makedirs(out, exist_ok=True)
    rows = []
    for y in range(t - 4, t + 1):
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
        subs21 = [ex.to_text(d["body"], d["filename"]) for d in docs if d["type"].startswith("EX-21")]
        ex.save(f"{out}/FY{y}.txt", "\n\n".join(parts))
        rows.append({"fy": y, "filed": r["filed"], "acc": r["acc"], "period": r["period"], "form": r["form"],
                     "ex21": "\n".join(subs21)})
        print("annual", y, r["filed"], r["acc"], flush=True)
    json.dump(rows, open(f"{ROOT}/{case}/annual/annual.json", "w"), indent=1)
    return rows


def company_facts(case, cik, T):
    try:
        j = json.loads(ex.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
                              f"{ex.RAW}/companyfacts_{cik}.json"))
    except Exception as e:                               # no XBRL (filers before 2009-2011)
        print("no company facts:", e)
        j = {"facts": {}}
    rows = []
    for tax, concepts in j.get("facts", {}).items():
        for concept, d in concepts.items():
            for unit, vals in d.get("units", {}).items():
                for v in vals:
                    if v.get("filed", "9999") <= T:
                        rows.append({"concept": f"{tax}:{concept}", "unit": unit, "start": v.get("start", ""),
                                     "end": v["end"], "val": v["val"], "fy": v.get("fy"), "fp": v.get("fp"),
                                     "form": v.get("form"), "filed": v["filed"], "accn": v["accn"]})
    ex.write_csv(f"{ROOT}/{case}/financials.csv", rows,
                 ["concept", "unit", "start", "end", "val", "fy", "fp", "form", "filed", "accn"])
    print("company facts kept:", len(rows))


# ---------------------------------------------------------------- pseudonymization
def name_variants(name):
    """'TRINITY CAPITAL CORP' -> regex matching 'Trinity Capital Corporation', 'TRINITY CAPITAL', etc."""
    core = re.sub(r"(?i)" + SUFFIXES + r"\s*$", "", name.strip()).strip(" ,.")
    if not core:
        return None
    words = [re.escape(w) for w in re.split(r"[\s\-]+", core) if w]
    return r"(?i)\b" + r"[\s\-]*".join(words) + SUFFIXES + r"\b"


def person_variants(owner):
    """Form 4 names are 'LAST FIRST MIDDLE'; match 'First Last', 'First M. Last', 'First Middle Last'."""
    p = [w for w in re.split(r"[\s,]+", owner.strip()) if w]
    if len(p) < 2:
        return []
    last, first = p[0], p[1]
    mid = p[2] if len(p) > 2 else ""
    pats = [rf"(?i)\b{re.escape(first)}\s+(?:{re.escape(mid[:1])}\.?\s+|{re.escape(mid)}\s+)?{re.escape(last)}\b"
            if mid else rf"(?i)\b{re.escape(first)}\s+(?:[A-Z]\.\s+)?{re.escape(last)}\b"]
    pats.append(rf"\b(?:Mr|Ms|Mrs|Dr)\.?\s+{re.escape(last.title())}\b")
    pats.append(rf"\b{re.escape(last.upper())},?\s+{re.escape(first.upper())}\b")
    return pats


def build_mapping(case, cik, info_json, annual_rows):
    sub = json.load(open(info_json))
    m = []                                               # (regex, replacement), longest first
    names = [sub["name"]] + [f["name"] for f in sub.get("formerNames", [])]
    for n in names:
        v = name_variants(n)
        if v:
            m.append((v, "Company A"))
    first = re.split(r"\s+", sub["name"].strip())[0]
    if len(first) >= 5 and first.upper() not in {"FIRST", "UNITED", "AMERICAN", "NATIONAL", "GENERAL", "INTERNATIONAL"}:
        m.append((rf"(?i)\b{re.escape(first)}\b", "CompanyA"))
    texts = [open(f"{ROOT}/{case}/annual/FY{r['fy']}.txt", errors="replace").read()[:60000] for r in annual_rows]
    for tk in set(sub.get("tickers", [])) | tickers_in(texts):
        m.append((rf"(?i)\b{re.escape(tk)}(?:\.?[A-Z]{{1,2}})?\b", "TICKA"))
    k = 0
    generic = {"the", "of", "and", "a", "an", "company", "corporation", "capital", "bank", "national", "trust",
               "services", "financial", "insurance", "group", "holdings", "subsidiaries", "subsidiary", "new",
               "investment", "fund", "inc", "llc", "corp", "limited", "liability", "partnership", "state"}
    seen = set()
    for r in annual_rows:                                # subsidiaries listed in Exhibit 21
        for line in r["ex21"].splitlines():
            for cell in re.split(r"\s*\|\s*|\s{3,}", line):
                s = re.split(r",\s+(?:a|an)\s|\s+\(|\s+-\s+|\s+–\s+", cell.strip())[0].strip(" .,|")
                s = re.sub(r"^(?:and|with|the|its|of)\s+", "", s, flags=re.I)
                if not s[:1].isupper() or re.search(r"(?i)exhibit|^(?:a|an|with|new mexico|new york|new jersey)\b", s):
                    continue
                if re.search(r"(?i)^(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}", s):
                    continue
                core = re.sub(r"(?i)" + SUFFIXES + r"\s*$", "", s).strip(" ,.")
                words = [w for w in re.split(r"[\s\-]+", core) if w]
                if not (2 <= len(words) <= 7) or len(s) > 70 or re.search(r"(?i)subsidiar|jurisdiction|incorporat|organiz|name of", s):
                    continue
                if all(w.lower().strip("&.,") in generic or len(w) < 3 for w in words) or core.lower() in seen:
                    continue
                seen.add(core.lower())
                v = name_variants(s)
                if v:
                    k += 1
                    m.append((v, f"Subsidiary {k}"))
    people = set()
    f4 = f"{ROOT}/{case}/external/form4.csv"
    if os.path.exists(f4):
        for row in csv.DictReader(open(f4)):
            for o in row["owner"].split(";"):
                if o.strip() and not re.search(r"(?i)(inc|corp|llc|fund|trust|partners|l\.p\.)", o):
                    people.add(o.strip())
    for i, o in enumerate(sorted(people), 1):
        for p in person_variants(o):
            m.append((p, f"Person {i}"))
    for pat, rep in list(m):                             # acronyms: 'TCC' for Trinity Capital Corp, 'LANB'
        if rep.startswith(("Company", "Subsidiary")) and not rep.startswith("CompanyA"):
            src = [n for n in names] if rep == "Company A" else []
            words = re.findall(r"[A-Za-z]+", re.sub(r"\(\?[^)]*\)|\\[bsS]|\[\\s\\-\]\+|\\", " ", pat))
            words = [w for w in words if w.upper() not in {"INC", "INCORPORATED", "CORPORATION", "CO", "COMPANY",
                                                            "LTD", "LIMITED", "LLC", "PLC", "N", "A", "BANCSHARES",
                                                            "BANCORP", "HOLDINGS", "HOLDING", "I"}]
            for n in src:
                ac = "".join(w[0] for w in re.findall(r"[A-Za-z]+", n)).upper()
                if len(ac) >= 3:
                    m.append((rf"\b(?:{ac}|{ac.lower()})\b", "ACA"))
            ac = "".join(w[0] for w in words).upper()
            if len(ac) >= 3:
                m.append((rf"\b(?:{ac}|{ac.lower()})\b", "AC" + rep.split()[-1]))
    addr = (sub.get("addresses") or {}).get("business") or {}
    if addr.get("city"):
        m.append((rf"(?i)\b{re.escape(addr['city'])}\b", "City X"))
    states = {"NM": "New Mexico", "SC": "South Carolina", "WA": "Washington", "CA": "California", "TX": "Texas",
              "NY": "New York", "NJ": "New Jersey", "FL": "Florida", "GA": "Georgia", "IL": "Illinois",
              "OH": "Ohio", "PA": "Pennsylvania", "MA": "Massachusetts", "MI": "Michigan", "NC": "North Carolina",
              "VA": "Virginia", "CO": "Colorado", "AZ": "Arizona", "TN": "Tennessee", "MO": "Missouri",
              "WI": "Wisconsin", "MN": "Minnesota", "IN": "Indiana", "MD": "Maryland", "OR": "Oregon",
              "CT": "Connecticut", "UT": "Utah", "NV": "Nevada", "KY": "Kentucky", "LA": "Louisiana",
              "AL": "Alabama", "OK": "Oklahoma", "IA": "Iowa", "KS": "Kansas", "AR": "Arkansas", "MS": "Mississippi"}
    for a2 in (sub.get("addresses") or {}).values():
        z = (a2 or {}).get("zipCode") or ""
        if re.fullmatch(r"\d{5}(-\d{4})?", z):
            m.append((rf"\b{z[:5]}(?:-\d{{4}})?\b", "00000"))
        if (a2 or {}).get("street1"):
            m.append((rf"(?i)\b{re.escape(a2['street1'])}\b", "1 Main Street"))
    st = states.get(addr.get("stateOrCountry", ""))
    if st:                                               # home state of a regional business (banks) identifies it
        m.append((rf"\b{re.escape(st)}\b", "State S"))
    m.append((rf"\b0*{cik}\b", "0000000000"))
    extra = f"{ROOT}/{case}/private/extra.json"            # hand-listed brands and places that name the firm
    if os.path.exists(extra):
        for e in json.load(open(extra)):
            m.append((e["pattern"], e["replacement"]))
    m.sort(key=lambda x: -len(x[0]))
    return m


SCRUB = [   # identifiers on cover pages and in letters (after the name mapping)
    (r"(?i)\b(?:https?://)?www\.[\w\-]+(?:\.[\w\-]+)+\S*", "www.companya.example"),
    (r"(?i)\b[\w.\-]+@[\w\-]+(?:\.[\w\-]+)+", "contact@companya.example"),
    (r"\(?\b\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4}\b", "(000) 000-0000"),
    (r"\b([A-Z]{2}|State S)(,?\s+)\d{5}(?:-\d{4})?\b", r"\1\g<2>00000"),
    (r"\b\d{2}-\d{7}\b", "00-0000000"),
    (r"\b0{0,2}[01]-\d{5}\b", "000-00000"),
]


def tickers_in(texts):
    out = set()
    for t in texts:
        for mm in re.finditer(r"(?i)(?:trading\s+)?(?:symbol|ticker)[^.\n]{0,40}?[\"\u201c\u2018']?\b([A-Z]{3,5})\b", t):
            w = mm.group(1)
            if w.isupper() and w not in {"THE", "AND", "OTC", "BB", "NYSE", "NASD", "AMEX", "UNDER", "FOR"}:
                out.add(w)
    return out


def apply(m, text):
    for pat, rep in m:
        text = re.sub(pat, rep, text)
    for pat, rep in SCRUB:
        text = re.sub(pat, rep, text)
    return text


# ---------------------------------------------------------------- store
def source_class(group, form):
    """Default class by document type (design: AS 1105). Agents cannot change it; the ledger may refine it for
    the auditor's report and audited figures (see store.py)."""
    if group == "letters":
        return "independent" if form == "UPLOAD" else "management"
    if group in ("form4", "nt"):
        return "independent"
    return "management"


def build_store(case, m, annual_rows, T):
    src, dst = f"{ROOT}/{case}", f"{ROOT}/{case}/store"
    os.makedirs(dst, exist_ok=True)
    docs = []

    def put(rel_in, rel_out, doc_id, form, filed, period, cls):
        text = open(f"{src}/{rel_in}", encoding="utf-8", errors="replace").read()
        ex.save(f"{dst}/{rel_out}", apply(m, text))
        docs.append({"doc_id": doc_id, "form": form, "filed": filed, "period": period, "path": rel_out,
                     "class": cls, "lines": text.count("\n") + 1})

    for r in annual_rows:
        put(f"annual/FY{r['fy']}.txt", f"annual/FY{r['fy']}.txt", f"10K_FY{r['fy']}", r["form"], r["filed"],
            r["period"], "management")
    man = list(csv.DictReader(open(f"{src}/external/manifest.csv")))
    for r in man:
        if r["status"] != "kept" or not r["file"] or r["file"].endswith(".csv"):
            continue
        g = ex.group(r["form"])
        doc_id = os.path.splitext(r["file"])[0].replace("/", "_")
        put(f"external/{r['file']}", f"{g}/{os.path.basename(r['file'])}", doc_id, r["form"], r["filed"],
            r["period"], source_class(g, r["form"]))
    for f in ("events.md", "8k_events.csv", "nt.csv", "letters.csv", "form4.csv", "form4_quarterly.csv",
              "proxy_index.csv"):
        if os.path.exists(f"{src}/external/{f}"):
            ex.save(f"{dst}/tables/{f}", apply(m, open(f"{src}/external/{f}").read()))
    if os.path.exists(f"{src}/financials.csv"):
        ex.save(f"{dst}/tables/financials.csv", open(f"{src}/financials.csv").read())
    bad = [d for d in docs if d["filed"] > T]
    if bad:
        sys.exit(f"CHECK FAILED: {len(bad)} documents filed after T")
    ex.write_csv(f"{dst}/manifest.csv", docs, ["doc_id", "form", "filed", "period", "path", "class", "lines"])
    print(f"store: {len(docs)} documents, all filed on or before {T}")


def leak_check(case, m):
    """Count remaining mentions of the real name in the store (pilot-level check, reported, not enforced)."""
    sub = json.load(open(f"{ex.RAW}/submissions_{json.load(open(f'{ROOT}/{case}/external/case.json'))['cik']}.json"))
    core = re.sub(r"(?i)" + SUFFIXES + r"\s*$", "", sub["name"]).strip()
    n = 0
    for dp, _, fs in os.walk(f"{ROOT}/{case}/store"):
        for f in fs:
            n += len(re.findall(re.escape(core), open(os.path.join(dp, f), errors="replace").read(), re.I))
    print(f"leak check: '{core}' remains {n} times in the store")
    return n


def build(case, cik, t, store_only=False):
    if not store_only:
        ex.build(case, cik, t)
    meta = json.load(open(f"{ROOT}/{case}/external/case.json"))
    if store_only:
        rows = json.load(open(f"{ROOT}/{case}/annual/annual.json"))
    else:
        info, subs = ex.submissions(cik)
        rows = annual_reports(case, cik, t, subs, meta["T"])
        company_facts(case, cik, meta["T"])
    import shutil
    shutil.rmtree(f"{ROOT}/{case}/store", ignore_errors=True)
    m = build_mapping(case, cik, f"{ex.RAW}/submissions_{cik}.json", rows)
    os.makedirs(f"{ROOT}/{case}/private", exist_ok=True)
    json.dump([{"pattern": p, "replacement": r} for p, r in m], open(f"{ROOT}/{case}/private/mapping.json", "w"),
              indent=1)
    build_store(case, m, rows, meta["T"])
    n = leak_check(case, m)
    pub = {"case": case, "fiscal_year": t, "T": meta["T"], "sic": meta["sic"], "sic_desc": meta["sic_desc"],
           "industry": "bank" if int(meta["sic"] or 0) // 100 in (60, 61) else "general",
           "name_left_in_store": n}
    json.dump(pub, open(f"{ROOT}/{case}/store/case.json", "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("--cik", type=int, required=True)
    ap.add_argument("--t", type=int, required=True)
    ap.add_argument("--store-only", action="store_true", help="redo pseudonymization and store from the downloads")
    a = ap.parse_args()
    build(a.case, a.cik, a.t, a.store_only)


if __name__ == "__main__":
    main()
