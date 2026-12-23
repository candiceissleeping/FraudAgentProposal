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
    p = f"{R}/{case}/private/extra.json"
    old = json.load(open(p)) if os.path.exists(p) else []
    have = {e["pattern"] for e in old}
    new = [{"pattern": a, "replacement": b} for a, b in dict.fromkeys(pats) if a not in have]
    json.dump(old + new, open(p, "w"), indent=1)
    print(case, "added", len(new), sorted({e["replacement"] for e in new}), [e["pattern"][:40] for e in new if e["replacement"] in ("City X","TICKA")][:6], sorted(sig)[:8])
for c in sys.argv[1:]:
    main(c)
