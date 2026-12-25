"""Run experiment.audit_v5.build --store-only with a filtered mapping (this experiment only; build.py untouched).
Drops acronym/ticker patterns that are common lowercase English words in 10-K text (e.g. 'are', 'llc'),
or makes tickers case-sensitive when their lowercase form is a common word."""
import sys, os, re, glob, json, collections
sys.path.insert(0, "/root/w/repo")
import experiment.audit_v5.build as B
FREQ = "/root/w/s/lowfreq.json"
if not os.path.exists(FREQ):
    c = collections.Counter()
    for f in glob.glob("/root/w/10k/*.txt"):
        c.update(re.findall(r"\b[a-z]{2,6}\b", open(f, errors="replace").read()))
    json.dump({k: v for k, v in c.items() if v >= 5}, open(FREQ, "w"))
LOW = json.load(open(FREQ))
LEGAL = {"llc", "inc", "ltd", "plc", "lp", "llp", "corp", "co", "na", "sa", "ag", "nv", "bv", "gmbh", "usa", "us"}
def common(w):
    w = w.lower(); return w in LEGAL or LOW.get(w, 0) >= 20
orig = B.build_mapping
def fixed(*a, **k):
    out, dropped = [], []
    for pat, rep in orig(*a, **k):
        m = re.fullmatch(r"\\b\(\?:([A-Z]+)\|([a-z]+)\)\\b", pat)
        if m and rep.startswith("AC") and common(m.group(1)):
            dropped.append((pat, rep)); continue
        if rep == "TICKA":
            mt = re.match(r"\(\?i\)\\b([A-Za-z]+)", pat)
            if mt and common(mt.group(1)):
                out.append((pat.replace("(?i)", "", 1), rep)); dropped.append((pat, "->case-sensitive")); continue
        out.append((pat, rep))
    print("mask-fix dropped:", dropped, file=sys.stderr)
    return out
B.build_mapping = fixed
case, cik, t = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
B.build(case, cik, t, True)
