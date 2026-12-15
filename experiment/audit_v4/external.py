"""External evidence library for audit agent v4 (design: results/audit_v4/design.md, sections 4-6.1). No model calls.

  python -m experiment.audit_v4.external build c004 --cik 99771 --t 2010
  python -m experiment.audit_v4.external check c004

For one case, lists every filing of the company in the SEC submissions API and keeps only the filings that
  - are of a kept form (10-Q, 8-K, NT 10-K/10-Q, DEF 14A, Form 4, SEC comment letters UPLOAD/CORRESP),
  - amendments (form ending in /A) are kept like their base form; amended annual reports go to amend/,
  - were filed after the start of fiscal year t-4 and on or before T, the EDGAR filing date of the original
    fiscal-year-t 10-K (for comment letters the EDGAR date is the date the SEC made them public).
Every filing seen is written to manifest.csv with the reason it was kept or dropped, so the cut-off can be checked.

Output, data/audit_v4/<case>/external/:
  manifest.csv              every filing of the company: form, filed, accession, status, file
  10q/<filed>_<period>.txt  main document of each 10-Q (_amended for a 10-Q/A)
  amend/<filed>_<form>_<period>.txt  amended annual reports (10-K/A) filed on or before T
  8k/<filed>_<acc>.txt      main document and EX-99 exhibits (press releases) of each 8-K
  8k_events.csv             one row per 8-K item: date, item, item name, first words after the item heading
  nt/<filed>_<form>.txt     notification of late filing, and nt.csv with the stated reason
  proxy/<filed>.txt         full text of each DEF 14A, and proxy_index.csv: line numbers of the key sections
  form4.csv                 one row per non-derivative transaction of an officer or director (from the XML)
  form4_quarterly.csv       open-market purchases (P) and sales (S) of officers and directors, by quarter
  letters/<filed>_<form>_<acc>.txt  SEC comment letters (UPLOAD) and company responses (CORRESP)
  letters.csv               date, direction, filing referred to, topic counts
  events.md                 one time line of all of the above, built by this program
Raw downloads are cached in data/audit_v4/raw/ (not committed).
"""
import argparse
import binascii
import csv
import datetime as dt
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

ROOT = "data/audit_v4"
RAW = f"{ROOT}/raw"
ANNUAL = {"10-K", "10-K405", "10-KSB", "10-KSB40", "10-KT"}
GROUP = {"10-Q": "10q", "10-Q405": "10q", "10-QSB": "10q", "8-K": "8k", "NT 10-K": "nt", "NT 10-Q": "nt",
         "NT 10-KSB": "nt", "NT 10-QSB": "nt", "DEF 14A": "proxy", "4": "form4", "UPLOAD": "letters",
         "CORRESP": "letters"}
ITEMS_2004 = {  # 8-K items from August 2004
    "1.01": "entry into a material definitive agreement", "1.02": "termination of a material definitive agreement",
    "1.03": "bankruptcy or receivership", "2.01": "completion of acquisition or disposition of assets",
    "2.02": "results of operations and financial condition", "2.03": "creation of a direct financial obligation",
    "2.04": "triggering events that accelerate an obligation", "2.05": "exit or disposal activities",
    "2.06": "material impairments", "3.01": "notice of delisting or failure to satisfy a listing rule",
    "3.02": "unregistered sales of equity securities", "3.03": "material modification of rights of security holders",
    "4.01": "changes in registrant's certifying accountant",
    "4.02": "non-reliance on previously issued financial statements",
    "5.01": "changes in control of registrant", "5.02": "departure or appointment of directors or officers",
    "5.03": "amendments to articles of incorporation or bylaws; change in fiscal year",
    "5.04": "temporary suspension of trading under employee benefit plans", "5.05": "amendments to the code of ethics",
    "5.07": "submission of matters to a vote of security holders", "5.08": "shareholder director nominations",
    "6.01": "ABS informational material", "7.01": "Regulation FD disclosure", "8.01": "other events",
    "9.01": "financial statements and exhibits"}
ITEMS_OLD = {  # 8-K items before August 2004
    "1": "changes in control of registrant", "2": "acquisition or disposition of assets", "3": "bankruptcy or receivership",
    "4": "changes in registrant's certifying accountant", "5": "other events", "6": "resignations of registrant's directors",
    "7": "financial statements and exhibits", "8": "change in fiscal year", "9": "Regulation FD disclosure",
    "10": "amendments to the code of ethics", "11": "temporary suspension of trading under employee benefit plans",
    "12": "results of operations and financial condition"}
TOPICS = {  # keyword groups for comment letters; counts only, no judgement
    "revenue": r"revenue recogni|recogniz\w* revenue|deferred revenue|bill[- ]and[- ]hold|multiple[- ]element",
    "loans_allowance": r"allowance for loan|loan loss|provision for loan|impaired loan|troubled debt|non-?accrual|"
                       r"other real estate owned|OREO|charge-?offs?|appraisal",
    "estimates_impairment": r"impairment|fair value|valuation allowance|other-than-temporar|goodwill|reserve",
    "internal_control": r"internal control|disclosure controls|material weakness",
    "segments": r"segment",
    "non_gaap": r"non-GAAP|Regulation G",
    "mdna_liquidity": r"liquidity|capital resources|MD&A|management's discussion",
    "regulatory": r"consent order|written agreement|cease and desist|memorandum of understanding|regulator",
}
PROXY_KEYS = {
    "executive_compensation": r"executive compensation|compensation discussion and analysis|summary compensation table",
    "bonus_targets": r"annual incentive|bonus plan|performance goals?|incentive plan",
    "related_transactions": r"certain relationships|related (party|person) transactions|transactions with related",
    "audit_fees": r"audit fees|principal account|independent (registered public )?account",
    "audit_committee": r"audit committee report|report of the audit committee",
    "board_independence": r"director independence|corporate governance|board of directors and committees",
}


# ---------------------------------------------------------------- EDGAR access
def ua():
    c = os.environ.get("SEC_UA") or ("academic-research " + os.environ.get("SEC_CONTACT", "")).strip()
    if c == "academic-research":
        sys.exit("set SEC_CONTACT (the SEC requires a contact in the User-Agent)")
    return c


def get(url, path=None):
    if path and os.path.exists(path):
        return open(path, "rb").read()
    req = urllib.request.Request(url, headers={"User-Agent": ua(), "Accept-Encoding": "identity"})
    for attempt in range(4):
        try:
            body = urllib.request.urlopen(req, timeout=120).read()
            break
        except Exception:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    time.sleep(0.25)                                     # far below the SEC limit of 10 requests a second
    if path:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(body)
    return body


def submissions(cik):
    path = f"{RAW}/submissions_{cik}.json"
    j = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", path))
    blocks = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):
        blocks.append(json.loads(get(f"https://data.sec.gov/submissions/{f['name']}", f"{RAW}/{f['name']}")))
    out = []
    for b in blocks:
        n = len(b["form"])
        for i in range(n):
            out.append({"form": b["form"][i], "filed": b["filingDate"][i], "acc": b["accessionNumber"][i],
                        "period": b["reportDate"][i], "items": (b.get("items") or [""] * n)[i],
                        "primary": (b.get("primaryDocument") or [""] * n)[i]})
    return {"name": j["name"], "sic": j.get("sic"), "sic_desc": j.get("sicDescription")}, \
        sorted(out, key=lambda r: (r["filed"], r["acc"]))


def filing_docs(cik, acc):
    """Documents of one filing from its full submission text: list of dicts type, filename, text."""
    raw = get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{acc}.txt",
              f"{RAW}/{cik}_{acc}.txt").decode("latin-1")
    docs = []
    for block in re.findall(r"(?s)<DOCUMENT>(.*?)</DOCUMENT>", raw):
        typ = (re.search(r"<TYPE>([^\n<]+)", block) or [None, ""])[1].strip()
        name = (re.search(r"<FILENAME>([^\n<]+)", block) or [None, ""])[1].strip()
        body = (re.search(r"(?s)<TEXT>(.*?)</TEXT>", block) or [None, ""])[1]
        docs.append({"type": typ, "filename": name, "body": body})
    return docs


def to_text(body, filename=""):
    """Plain text of a document body: HTML stripped, uuencoded PDF converted with pdftotext."""
    s = body.lstrip()
    if s.startswith(("begin ", "<PDF>")) or filename.lower().endswith(".pdf"):
        return pdf_text(s)
    if s.startswith("<XML>") or s.startswith("<?xml"):
        return s
    if re.search(r"(?i)<(html|div|p|table|font)\b", body):
        body = re.sub(r"(?is)<(script|style).*?</\1>", " ", body)
        body = re.sub(r"(?i)</t[dh]>", " | ", body)
        body = re.sub(r"(?i)</tr>|<br\s*/?>|</p>|</div>|</h\d>", "\n", body)
        body = html.unescape(re.sub(r"<[^>]+>", " ", body))
    body = re.sub(r"(?i)</?page>", "", body).replace("\xa0", " ")
    body = re.sub(r"[ \t]+", " ", body)
    body = re.sub(r"(\|\s*)+\|", "|", body)
    return re.sub(r"\n\s*\n+", "\n", body).strip()


def pdf_text(s):
    lines = s.splitlines()
    k = next((i for i, l in enumerate(lines) if l.startswith("begin ")), None)
    if k is None:
        return "(no uuencoded PDF found)"
    data = bytearray()
    for line in lines[k + 1:]:
        if line.strip() == "end":
            break
        if not line:
            continue
        n = (ord(line[0]) - 32) & 63                     # declared number of bytes on this line
        chunk = bytearray()
        body = line[1:]
        for g in range(0, len(body) - 3, 4):            # decode by hand: encoders differ in padding
            a, b, c, d = [(ord(ch) - 32) & 63 for ch in body[g:g + 4]]
            chunk += bytes([((a << 2) | (b >> 4)) & 255, ((b << 4) | (c >> 2)) & 255, ((c << 6) | d) & 255])
        data += chunk[:n]
    with tempfile.NamedTemporaryFile(suffix=".pdf") as fh:
        fh.write(bytes(data))
        fh.flush()
        r = subprocess.run(["pdftotext", "-layout", fh.name, "-"], capture_output=True)
    return r.stdout.decode("utf-8", "replace").strip() or "(pdftotext returned no text)"


# ---------------------------------------------------------------- the case window
def window(subs, t):
    """T = filing date of the original fiscal-year-t 10-K; start = first day of fiscal year t-4."""
    def original(year):
        fs = [r for r in subs if r["form"] in ANNUAL and r["period"][:4] == str(year)]
        return min(fs, key=lambda r: r["filed"]) if fs else None
    tk = original(t)
    if tk is None:
        sys.exit(f"no original 10-K for fiscal year {t}")
    first = original(t - 4)
    if first:
        end = dt.date.fromisoformat(first["period"])
    else:                                                # fiscal year t-4 report missing: use t's period end - 5y
        end = dt.date.fromisoformat(tk["period"]).replace(year=t - 5)
    start = (end.replace(year=end.year - 1) if first else end) + dt.timedelta(days=1)
    return start.isoformat(), tk["filed"], tk


def base_form(form):
    return form[:-2] if form.endswith("/A") else form


def group(form):
    """Folder for a kept form; amendments filed on or before T are kept with their base form (change log
    2026-12-08: an amendment public before T is information the market had), amended annual reports go to amend/."""
    b = base_form(form)
    if form == "4/A":                                    # repeats the original report's trades; would double count
        return None
    if form.endswith("/A") and b in ANNUAL:
        return "amend"
    return GROUP.get(b)


def status(r, start, T):
    if group(r["form"]) is None:
        return "dropped: form not used"
    if r["filed"] > T:
        return "dropped: after T"
    if r["filed"] < start:
        return "dropped: before window"
    return "kept"


# ---------------------------------------------------------------- per form
def main_doc(docs, form):
    for d in docs:
        if d["type"] == form:
            return d
    return docs[0] if docs else {"type": "", "filename": "", "body": ""}


def eightk_events(r, text):
    rows = []
    codes = [c.strip() for c in (r["items"] or "").split(",") if c.strip()]
    if codes:
        for c in codes:
            m = re.search(r"(?is)item\s*" + re.escape(c) + r"\.?(.{0,600})", text)
            rows.append({"filed": r["filed"], "acc": r["acc"], "item": c,
                         "item_name": ITEMS_2004.get(c, "") + (" (amendment)" if r["form"].endswith("/A") else ""),
                         "first_words": snippet(m[1]) if m else ""})
    else:                                                # before August 2004: item numbers from the headings
        for m in re.finditer(r"(?im)^\s*item\s+(\d{1,2})\.?\s*(.{0,600})", text):
            rows.append({"filed": r["filed"], "acc": r["acc"], "item": m[1], "item_name": ITEMS_OLD.get(m[1], ""),
                         "first_words": snippet(m[2])})
    return rows


def snippet(s, n=240):
    s = re.sub(r"\s+", " ", s).strip(" .|-")
    return s[:n] + ("..." if len(s) > n else "")


def nt_reason(text):
    text = re.sub(r"(?is)state\s+below\s+in\s+reasonable\s+detail.{0,400}?time\s+period\.?", " ", text)
    m = re.search(r"(?is)part\s+iii\b.*?narrative(.*?)(part\s+iv\b|$)", text) or \
        re.search(r"(?is)part\s+iii\b(.*?)(part\s+iv\b|$)", text)
    return snippet(m[1], 1200) if m else snippet(text, 600)


def proxy_index(filed, text):
    rows = []
    seen = set()
    for i, line in enumerate(text.splitlines(), 1):
        h = line.strip()
        if not h or len(h) > 100 or "|" in h or h.endswith((",", ";")):    # headings only, not table rows
            continue
        for k, pat in PROXY_KEYS.items():
            if re.search(pat, h, re.I) and (k, h.lower()) not in seen:
                seen.add((k, h.lower()))
                rows.append({"filed": filed, "line": i, "section": k, "heading": h})
    return rows


def form4_rows(r, docs):
    out = []
    for d in docs:
        m = re.search(r"(?s)<XML>(.*?)</XML>", d["body"])
        if not m:
            continue
        try:
            x = ET.fromstring(m[1].strip())
        except ET.ParseError:
            continue
        owners = x.findall("reportingOwner")
        name = "; ".join(o.findtext("reportingOwnerId/rptOwnerName", "") for o in owners)
        rel = owners[0].find("reportingOwnerRelationship") if owners else None
        flag = lambda tag: rel is not None and (rel.findtext(tag) or "").strip() in ("1", "true")
        title = (rel.findtext("officerTitle") if rel is not None else "") or ""
        for tr in x.findall("nonDerivativeTable/nonDerivativeTransaction"):
            v = lambda p: (tr.findtext(p) or "").strip()
            out.append({"filed": r["filed"], "acc": r["acc"], "owner": name, "director": flag("isDirector"),
                        "officer": flag("isOfficer"), "ten_pct": flag("isTenPercentOwner"), "title": title.strip(),
                        "date": v("transactionDate/value"), "code": v("transactionCoding/transactionCode"),
                        "shares": v("transactionAmounts/transactionShares/value"),
                        "price": v("transactionAmounts/transactionPricePerShare/value"),
                        "acq_disp": v("transactionAmounts/transactionAcquiredDisposedCode/value"),
                        "owned_after": v("postTransactionAmounts/sharesOwnedFollowingTransaction/value")})
    return out


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def form4_quarterly(rows):
    q = defaultdict(lambda: Counter())
    for r in rows:
        if r["code"] not in ("P", "S") or not (r["officer"] or r["director"]) or not r["date"]:
            continue
        key = f"{r['date'][:4]}Q{(int(r['date'][5:7]) - 1) // 3 + 1}"
        q[key][r["code"] + "_n"] += 1
        q[key][r["code"] + "_shares"] += num(r["shares"])
        q[key][r["code"] + "_value"] += num(r["shares"]) * num(r["price"])
    return [{"quarter": k, "buys_n": v["P_n"], "buys_shares": round(v["P_shares"]), "buys_usd": round(v["P_value"]),
             "sells_n": v["S_n"], "sells_shares": round(v["S_shares"]), "sells_usd": round(v["S_value"])}
            for k, v in sorted(q.items())]


def letter_row(r, text):
    ref = re.search(r"(?is)(Form\s+10-[KQ]\w*|Form\s+8-K|Schedule\s+14A|Form\s+S-\d)[^.]{0,120}?"
                    r"(?:ended|filed)\s+([A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4})", text)
    refers = f"{re.sub(r'[ \t\r\n]+', ' ', ref[1])} ({ref[2]})" if ref else ""
    row = {"filed": r["filed"], "acc": r["acc"], "form": r["form"],
           "direction": "SEC to company" if r["form"] == "UPLOAD" else "company to SEC",
           "refers_to": refers,
           "closing": bool(re.search(r"(?i)completed (its|our) review|no further comments", text)),
           "chars": len(text)}
    for k, pat in TOPICS.items():
        row[k] = len(re.findall(pat, text, re.I))
    return row


# ---------------------------------------------------------------- build
def write_csv(path, rows, fields=None):
    if not rows and not fields:
        open(path, "w").write("")
        return
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def save(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def build(case, cik, t):
    info, subs = submissions(cik)
    start, T, tk = window(subs, t)
    out = f"{ROOT}/{case}/external"
    os.makedirs(out, exist_ok=True)
    manifest, events8k, nts, pidx, f4, letters = [], [], [], [], [], []
    for r in subs:
        st = status(r, start, T)
        row = {**{k: r[k] for k in ("form", "filed", "acc", "period", "items")}, "status": st, "file": ""}
        manifest.append(row)
        if st != "kept":
            continue
        g = group(r["form"])
        try:
            docs = filing_docs(cik, r["acc"])
        except Exception as e:                           # EDGAR 5xx on one filing: record it and go on
            row["status"] = f"fetch_failed: {e}"
            print("FETCH FAILED", r["form"], r["filed"], r["acc"], e, flush=True)
            continue
        if g == "10q":
            d = main_doc(docs, r["form"])
            row["file"] = f"10q/{r['filed']}_{r['period']}{'_amended' if r['form'].endswith('/A') else ''}.txt"
            save(f"{out}/{row['file']}", to_text(d["body"], d["filename"]))
        elif g == "8k":
            parts = [d for d in docs if d["type"] in ("8-K", "8-K/A") or d["type"].startswith("EX-99")]
            text = "\n\n".join(f"=== {d['type']} {d['filename']} ===\n{to_text(d['body'], d['filename'])}" for d in parts)
            row["file"] = f"8k/{r['filed']}_{r['acc']}.txt"
            save(f"{out}/{row['file']}", text)
            events8k += eightk_events(r, to_text(main_doc(docs, r["form"])["body"]))
        elif g == "amend":
            d = main_doc(docs, r["form"])
            row["file"] = f"amend/{r['filed']}_{r['form'].replace('/', '-')}_{r['period']}.txt"
            save(f"{out}/{row['file']}", to_text(d["body"], d["filename"]))
        elif g == "nt":
            d = main_doc(docs, r["form"])
            text = to_text(d["body"], d["filename"])
            row["file"] = f"nt/{r['filed']}_{r['form'].replace(' ', '_')}.txt"
            save(f"{out}/{row['file']}", text)
            nts.append({"filed": r["filed"], "form": r["form"], "period": r["period"], "reason": nt_reason(text)})
        elif g == "proxy":
            d = main_doc(docs, r["form"])
            text = to_text(d["body"], d["filename"])
            row["file"] = f"proxy/{r['filed']}.txt"
            save(f"{out}/{row['file']}", text)
            pidx += proxy_index(r["filed"], text)
        elif g == "form4":
            f4 += form4_rows(r, docs)
            row["file"] = "form4.csv"
        elif g == "letters":
            text = "\n\n".join(to_text(d["body"], d["filename"]) for d in docs
                               if not d["filename"].lower().endswith((".jpg", ".gif", ".png")))
            row["file"] = f"letters/{r['filed']}_{r['form']}_{r['acc']}.txt"
            save(f"{out}/{row['file']}", text)
            letters.append(letter_row(r, text))
        print(r["filed"], r["form"], r["acc"], flush=True)
    write_csv(f"{out}/manifest.csv", manifest)
    write_csv(f"{out}/8k_events.csv", events8k, ["filed", "acc", "item", "item_name", "first_words"])
    write_csv(f"{out}/nt.csv", nts, ["filed", "form", "period", "reason"])
    write_csv(f"{out}/proxy_index.csv", pidx, ["filed", "line", "section", "heading"])
    write_csv(f"{out}/form4.csv", f4, ["filed", "acc", "owner", "director", "officer", "ten_pct", "title", "date",
                                       "code", "shares", "price", "acq_disp", "owned_after"])
    q4 = form4_quarterly(f4)
    write_csv(f"{out}/form4_quarterly.csv", q4,
              ["quarter", "buys_n", "buys_shares", "buys_usd", "sells_n", "sells_shares", "sells_usd"])
    write_csv(f"{out}/letters.csv", letters)
    meta = {"case": case, "cik": cik, "company": info["name"], "sic": info["sic"], "sic_desc": info["sic_desc"],
            "fiscal_year": t, "window_start": start, "T": T,
            "tenk_accession": tk["acc"], "built": dt.date.today().isoformat()}
    json.dump(meta, open(f"{out}/case.json", "w"), indent=1)
    save(f"{out}/events.md", timeline(meta, manifest, events8k, nts, q4, letters))
    check(case)


def timeline(meta, manifest, events8k, nts, q4, letters):
    ev = []
    for e in events8k:
        if e["item"] in ("9.01", "7"):
            continue
        ev.append((e["filed"], f"8-K item {e['item']} ({e['item_name']}): {e['first_words']}"))
    for n in nts:
        ev.append((n["filed"], f"{n['form']} (late filing, period {n['period']}): {snippet(n['reason'], 300)}"))
    for l in letters:
        topics = ", ".join(f"{k} {l[k]}" for k in TOPICS if l[k])
        ev.append((l["filed"], f"{l['form']} ({l['direction']}) refers to {l['refers_to'] or 'n/a'}; "
                               f"{'closing letter; ' if l['closing'] else ''}keyword counts: {topics or 'none'}"))
    for m in manifest:
        if m["status"] == "kept" and (m["form"] in ("10-Q", "10-Q405", "10-QSB", "DEF 14A") or
                                      (m["form"].endswith("/A") and base_form(m["form"]) in ANNUAL | {"10-Q", "10-QSB"})):
            ev.append((m["filed"], f"{m['form']} filed (period {m['period']})"))
    lines = [f"# External evidence time line: {meta['case']}", "",
             f"Fiscal year {meta['fiscal_year']}. Window: filings from {meta['window_start']} to T = {meta['T']} "
             f"(filing date of the fiscal-year 10-K). Built by a program from EDGAR, no model. Anything filed "
             f"after T is left out; amendments filed on or before T are included.", "", "## Events", ""]
    lines += [f"- {d}  {s}" for d, s in sorted(set(ev))]         # the same 8-K filed twice is shown once
    lines += ["", "## Officer and director open-market trades (Form 4), by quarter", ""]
    if q4:
        lines += ["| quarter | buys | buy shares | buy USD | sells | sell shares | sell USD |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {q['quarter']} | {q['buys_n']} | {q['buys_shares']:,} | {q['buys_usd']:,} | {q['sells_n']} | "
                  f"{q['sells_shares']:,} | {q['sells_usd']:,} |" for q in q4]
    else:
        lines.append("No open-market purchase or sale by an officer or director in the window.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- check
def check(case):
    out = f"{ROOT}/{case}/external"
    meta = json.load(open(f"{out}/case.json"))
    rows = list(csv.DictReader(open(f"{out}/manifest.csv")))
    kept = [r for r in rows if r["status"] == "kept"]
    bad = [r for r in kept if r["filed"] > meta["T"] or r["filed"] < meta["window_start"]]
    missing = [r for r in kept if r["file"] and not os.path.exists(f"{out}/{r['file']}")]
    print(f"\n{case} {meta['company']} FY{meta['fiscal_year']}  window {meta['window_start']} .. T {meta['T']}")
    print("kept by form:", dict(Counter(r["form"] for r in kept)))
    print("dropped:", dict(Counter(r["status"] for r in rows if r["status"] != "kept")))
    late = Counter(r["form"] for r in rows if r["status"] == "dropped: after T" and r["form"] in GROUP)
    print("used forms filed after T (left out):", dict(late))
    print("kept filings outside the window or amended:", len(bad), "| files missing:", len(missing))
    if bad or missing:
        sys.exit("CHECK FAILED")
    print("check passed")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("case")
    b.add_argument("--cik", type=int, required=True)
    b.add_argument("--t", type=int, required=True)
    c = sub.add_parser("check")
    c.add_argument("case")
    a = ap.parse_args()
    if a.cmd == "build":
        build(a.case, a.cik, a.t)
    else:
        check(a.case)


if __name__ == "__main__":
    main()
