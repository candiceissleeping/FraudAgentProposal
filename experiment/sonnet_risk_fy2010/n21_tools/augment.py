"""Add leak patterns (2010-era city, tickers, signer names) to private/extra.json from the raw annual reports."""
import json, os, re, sys, glob
R = "/root/w/repo/data/audit_v5"
TITLE = set("""chief executive financial officer president director chairman vice senior treasurer secretary controller
accounting principal operating board the and of trustee general partner manager member date signature title
attorney fact independent registered public firm company bank corporation inc dated by pursuant registrant
table contents exchange securities act commission stock market report form annual united states america new york internal revenue code pacific asia europe note notes bylaws south north central east west agreement plan""".split())
def names_in_sig(text):
    i = text.rfind("SIGNATURES")
    if i < 0: i = text.rfind("Signatures")
    sec = text[i:i+8000] if i >= 0 else ""
    j = re.search(r"(?i)exhibit index|index to exhibits|===== EX-", sec)
    if j: sec = sec[:j.start()]
    low = {}
    for w in re.findall(r"\b[a-z]{3,}\b", text): low[w] = low.get(w, 0) + 1
    sec = re.sub(r"/\s*S\s*/", " ", sec)
    out = set()
    for m in re.finditer(r"\b([A-Z][a-z]+(?:\s+[A-Z]\.)?(?:\s+[A-Z][a-z]+)?\s+(?:Mc|Mac|O')?[A-Z][a-z]{2,}(?:-[A-Z][a-z]+)?)\b", sec):
        ws = re.findall(r"[A-Za-z']+", m.group(1))
        if any(w.lower() in TITLE for w in ws): continue
        if low.get(ws[0].lower(), 0) >= 3 or low.get(ws[-1].lower(), 0) >= 3: continue
        out.add(m.group(1))
    return out

GENERIC = set("""inc corp corporation company co ltd llc lp plc group holdings holding international industries services service
financial bancorp bank trust fund energy systems technologies technology resources capital partners global american national
first united new the and of de income leasing equipment software data storage oil gas brands hospitality transport transportation
restaurants restaurant future interactive future healthcare health living concepts assisted agriculture poultry green planet
west east north south central city county state savings federal community products""".split())
STREET = r"\b\d{1,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Z0-9][A-Za-z0-9.']*\s+){0,4}(?:Street|St\.|Avenue|Ave\.?|Road|Rd\.?|Drive|Dr\.|Boulevard|Blvd\.?|Lane|Ln\.?|Way|Parkway|Pkwy\.?|Place|Plaza|Court|Ct\.|Circle|Highway|Hwy\.?|Pike|Square|Center|Centre|Turnpike)\b"
def extra2(case, texts):
    pats = []
    for t in texts:
        for m in re.finditer(r"\(Address of principal", t):
            head = t[max(0, m.start()-500):m.start()]
            for st in re.findall(STREET, head):
                pats.append((re.escape(st), "1 Main Street"))
    pats.append((r"(?i)\bhttps?://\S+", "http://companya.example"))
    pats.append((r"(?i)\b[a-z0-9][\w\-]*(?:\.[\w\-]+)*\.(?:com|net|org|biz|info|cn|us)\b", "companya.example"))
    pats.append((r"(?i)\b[\w\-]+\.(?:htm|html)\b", "document.htm"))
    cj = json.load(open(f"{R}/{case}/external/case.json"))
    names = [cj["company"]]
    sp = f"/root/w/repo/data/audit_v5/raw/submissions_{cj['cik']}.json"
    for cand in (sp, f"/root/w/repo/experiment/audit_v5/raw/submissions_{cj['cik']}.json"):
        if os.path.exists(cand):
            j = json.load(open(cand)); names += [x.get("name","") for x in j.get("formerNames", [])]
    alltext = "\n".join(texts)
    low = {}
    for w in re.findall(r"\b[a-z]{4,}\b", alltext): low[w] = low.get(w, 0) + 1
    words = set()
    for n in names:
        for w in re.findall(r"[A-Za-z][A-Za-z']{3,}", n):
            if w.lower() not in GENERIC: words.add(w.lower())
    DF = json.load(open("/root/w/s/docfreq.json"))   # in how many of 50 random 10-Ks a word appears (any case)
    words = {w for w in words if DF.get(w, 0) < 2}     # single-word masks only for rare words (moduslink, orthofix)
    for w in sorted(words):
        pats.append((r"(?i)\b" + r"\s?".join(re.escape(ch) for ch in w) + r"\b", "Company A"))
        if low.get(w, 0) <= 2:
            pats.append((rf"(?i)\b\w*{re.escape(w)}\w*\b", "Company A"))
    for n in names:                                    # two-word phrases of each name (Jack Henry, Stein Mart, Park National)
        ws = [w for w in re.findall(r"[A-Za-z][A-Za-z'&]*", n) if w.lower() not in ("inc", "corp", "co", "the", "ltd", "llc")]
        if len(ws) >= 2:
            pats.append((r"(?i)\b" + re.escape(ws[0]) + r"[\s\-]+" + re.escape(ws[1]) + r"\b", "Company A"))
    return pats, sorted(words)

def main(case):
    texts = [open(f, errors="replace").read() for f in sorted(glob.glob(f"{R}/{case}/annual/FY*.txt"))]
    pats = []
    for t in texts:
        for m in re.finditer(r"\(Address of principal", t):
            head = t[max(0, m.start()-400):m.start()]
            for c in re.findall(r"\n\s*([A-Z][A-Za-z.' ]{2,30}?),\s*(?:[A-Z][a-z]+(?: [A-Z][a-z]+)?|[A-Z]{2})\b", head):
                c = c.strip()
                if len(c) >= 4 and c.lower() not in ("suite", "box"):
                    pats.append((rf"(?i)\b{re.escape(c)}\b", "City X"))
        for tk in re.findall(r"(?:symbols?|ticker)\s+(?:of\s+)?[“\"'‘]?([A-Z]{2,5})[”\"'’]?\b", t) + \
                  re.findall(r"\b(?:NASDAQ|NYSE|AMEX|OTCBB|OTC|Nasdaq)\s*[:\-]\s*([A-Z]{2,5})\b", t):
            if tk not in ("OTC", "NYSE", "LLC", "THE", "AND", "USA"):
                pats.append((rf"\b{re.escape(tk)}\b", "TICKA"))
    sig = set()
    for t in texts[-2:]:
        sig |= names_in_sig(t)
    for i, n in enumerate(sorted(sig), 1):
        ws = n.split(); first, last = ws[0], ws[-1]
        pats.append((rf"\b{re.escape(first)}\s+(?:[A-Z]\.\s+|[A-Z][a-z]+\s+)?{re.escape(last)}\b", f"Signer {i}"))
        pats.append((rf"\b(?:Mr|Ms|Mrs|Dr)\.?\s+{re.escape(last)}\b", f"Signer {i}"))
    p2, ws = extra2(case, texts); pats += p2
    p = f"{R}/{case}/private/extra.json"
    old = json.load(open(p)) if os.path.exists(p) else []
    have = {e["pattern"] for e in old}
    new = [{"pattern": a, "replacement": b} for a, b in dict.fromkeys(pats) if a not in have]
    json.dump(old + new, open(p, "w"), indent=1)
    print(case, "added", len(new), sorted({e["replacement"] for e in new}), [e["pattern"][:40] for e in new if e["replacement"] in ("City X","TICKA")][:6], sorted(sig)[:8], 'namewords', ws)
for c in sys.argv[1:]:
    main(c)
