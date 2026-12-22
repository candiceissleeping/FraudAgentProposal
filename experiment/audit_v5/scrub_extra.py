"""Section 43: second-pass pseudonymization rules from what is still left in a built store.

The build masks the company name, subsidiaries, Form 4 insiders, city, state, zip and street. A scan of the
section 42 stores found three kinds of leaks it misses:
  - signers: names after "/s/" in signature blocks and certifications (officers, directors, outside signers),
  - words of the company's current or former names used alone (e.g. a brand-like first word),
  - the trading symbol.
This script reads the built store, finds these, and appends rules to <case>/private/extra.json, which build.py
applies on the next --store-only rebuild. A word that the store also uses in lower case (an ordinary English
word such as "price" or "learning") is masked only in full-name or title forms, never alone.

  python3 -m experiment.audit_v5.scrub_extra <case> [<case> ...]     # then: build <case> --cik .. --t .. --store-only
"""
import glob
import json
import os
import re
import sys

ROOT = "data/audit_v5"
STOP = {"INC", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LLC", "LP", "GROUP", "HOLDINGS", "HOLDING", "THE", "OF",
        "AND", "DE", "KY", "NEW", "TRUST", "REIT", "BANCORP", "BANCSHARES"}
STOPNAME = {"Person", "Company", "Subsidiary", "Brand", "City", "State", "Auditor", "Director", "Chairman", "President",
            "Chief", "Executive", "Officer", "Financial", "Vice", "Senior", "Dated", "Date", "Title", "By", "Signature",
            "Name", "Secretary", "Treasurer", "Controller", "Principal", "Accounting", "General", "Counsel", "Attorney",
            "Trustee", "Manager", "Member", "Independent", "Registered", "Public", "January", "February", "March",
            "April", "May", "June", "July", "August", "September", "October", "November", "December", "LLP", "LLC",
            "Inc", "Corp", "Partners", "Group", "Board", "Directors", "For", "And", "The", "Its", "On", "Behalf", "Of",
            "Chartered", "Accountants", "CPA", "CPAs", "Certified", "Co", "Ernst", "Young", "Deloitte", "Touche", "KPMG",
            "PricewaterhouseCoopers", "Grant", "Thornton", "BDO", "Seidman", "McGladrey", "Pullen", "Moss", "Adams"}


def texts(case):
    return "\n".join(open(f, errors="ignore").read()
                     for f in glob.glob(f"{ROOT}/{case}/store/**/*", recursive=True) if os.path.isfile(f)
                     and f.endswith((".txt", ".md")))


def flex(word):
    """match 'Steinberg', 'STEINBERG' and the small-caps rendering 'S TEINBERG'"""
    return re.escape(word[0]) + r"\s?" + re.escape(word[1:])


def common(word, text):
    return len(re.findall(rf"\b{re.escape(word.lower())}\b", text)) >= 3


def signers(text):
    out = set()
    for m in re.finditer(r"/s/\s*((?:[A-Z][A-Za-z'\-]*\.?\s?){1,6})", text):
        toks = []
        for t in re.findall(r"[A-Z][A-Za-z'\-]*\.?", m.group(1)):
            if t.rstrip(".") in STOPNAME:
                break
            toks.append(t)
        # rejoin small-caps splits: 'D', 'AVID' -> 'DAVID'
        j = []
        for t in toks:
            if j and len(j[-1]) == 1 and not j[-1].endswith(".") and t.isupper() and len(t) > 1:
                j[-1] += t
            else:
                j.append(t)
        if len(j) >= 2 and len(j[-1].rstrip(".")) >= 3:    # first may be an initial: 'B.F. Bailar'
            out.add((j[0].rstrip("."), j[-1].rstrip(".")))
    return out


def rules(case):
    text = texts(case)
    cik = json.load(open(f"{ROOT}/{case}/external/case.json"))["cik"]
    sub = json.load(open(f"{ROOT}/raw/submissions_{cik}.json"))
    new = []
    for i, (first, last) in enumerate(sorted(signers(text)), 1):
        if re.fullmatch(r"Person|Company|Subsidiary|Brand|City", first) or last in STOPNAME:
            continue
        rep = f"Person S{i}"
        f1 = flex(first) if len(first) > 1 else re.escape(first)
        new.append((rf"(?i)\b{f1}\.?\s*(?:[A-Z]\.?\s*){{0,2}}{flex(last)}\b", rep))
        new.append((rf"\b(?:Mr|Ms|Mrs|Dr)\.?\s+{flex(last)}\b", rep))
        if not common(last, text) and len(last) >= 4:
            new.append((rf"(?i)\b{flex(last)}\b", rep))
    names = [sub.get("name", "")] + [x.get("name", "") for x in sub.get("formerNames", [])]
    for n in names:
        for w in re.findall(r"[A-Za-z][A-Za-z\-']{2,}", n):
            if w.upper() in STOP or common(w, text):
                continue
            if re.search(rf"(?i)\b{re.escape(w)}\b", text):
                new.append((rf"(?i)\b{re.escape(w)}\b", "Company A"))
    for t in sub.get("tickers", []) or []:
        if len(t) >= 2 and re.search(rf"\b{re.escape(t)}\b", text):
            new.append((rf"\b{re.escape(t)}\b", "TICKER"))
    f = f"{ROOT}/{case}/private/extra.json"
    old = json.load(open(f)) if os.path.exists(f) else []
    have = {e["pattern"] for e in old}
    add = [{"pattern": p, "replacement": r} for p, r in dict.fromkeys(new) if p not in have]
    json.dump(old + add, open(f, "w"), indent=1)
    print(case, "added", len(add), "rules;", sorted({r for _, r in new if not r.startswith("Person")}),
          "signers", len({r for _, r in new if r.startswith("Person")}))


if __name__ == "__main__":
    for c in sys.argv[1:]:
        rules(c)
