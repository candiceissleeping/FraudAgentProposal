"""Round 5: red-flag base rates per pilot_design.md section 13."""
import json, csv, statistics, sys
from experiment.audit_v5.prompts import FLAG_TYPES
FRAUD = ["c004", "c042"]; CTRL = ["c035", "c009", "c018", "c060", "c022", "c002", "c057"]; OTHER = ["c015"]
TYPES = [t for t, _ in FLAG_TYPES] if isinstance(FLAG_TYPES[0], (list, tuple)) else list(FLAG_TYPES)
def load(c, r): return json.load(open(f"data/audit_v5/{c}/runs/v5p/judge/{r}.json"))["flags"]
def run_types(fl): return {f["type"] for f in fl if f.get("explained") != "yes"}
rows = []; present = {}
for c in FRAUD + CTRL + OTHER:
    r1, r2 = load(c, "ft_1"), load(c, "ft_2")
    present[c] = run_types(r1) & run_types(r2)
    nno = [sum(f.get("explained") == "no" for f in r) for r in (r1, r2)]
    grp = "fraud" if c in FRAUD else "control" if c in CTRL else "aaer_nonfraud"
    rows.append(dict(case=c, group=grp, n_flags_1=len(r1), n_flags_2=len(r2), n_no_1=nno[0], n_no_2=nno[1],
                     n_no_mean=sum(nno) / 2, **{t: int(t in present[c]) for t in TYPES}))
out = []
for t in TYPES:
    f = sum(t in present[c] for c in FRAUD); k = sum(t in present[c] for c in CTRL)
    verdict = "discriminating" if f == 2 and k <= 2 else "non-specific" if k >= 5 else "-"
    out.append((t, f, k, int(t in present["c015"]), verdict))
med = statistics.median(r["n_no_mean"] for r in rows if r["group"] == "control")
w = csv.writer(open("results/audit_v5/pilot_baserate_v5.csv", "w"))
w.writerow(list(rows[0])); [w.writerow(r.values()) for r in rows]
w.writerow([]); w.writerow(["type", "fraud_present_of_2", "control_present_of_7", "c015", "verdict"]); [w.writerow(o) for o in out]
for o in out: print(*o, sep="\t")
print("control median explained=no:", med)
for r in rows: print(r["case"], r["group"], r["n_flags_1"], r["n_flags_2"], r["n_no_1"], r["n_no_2"])
