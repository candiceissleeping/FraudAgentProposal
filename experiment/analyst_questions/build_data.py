"""Parse earnings-call transcripts into prepared remarks, Q&A and each analyst's first question.

Usage: python build_data.py <transcripts.parquet> <out_dir> [min_date]
Input is the public Hugging Face dataset kurry/sp500_earnings_transcripts (not redistributed here).
"""
import json
import os
import re
import sys

import pyarrow.parquet as pq

FIRM = re.compile(r"(?:with|from|of|at)\s+([A-Z][\w&\.'\- ]{1,40}?)(?:\.|,| Your| Please| You| is open|$)")
MIN_Q_WORDS = 15


def norm(s):
    return re.sub(r"[^a-z ]", "", s.lower()).strip()


def is_op(s):
    return norm(s) == "operator"


def parse(sc):
    start = None
    for i, x in enumerate(sc):
        if i >= 2 and is_op(x["speaker"]) and re.search("question", x["text"], re.I):
            start = i
            break
    if start is None:
        return None
    mgmt = {x["speaker"] for x in sc[:start] if not is_op(x["speaker"])}
    analysts, seen, n = [], set(), len(sc)
    for i in range(start, n - 1):
        if not is_op(sc[i]["speaker"]):
            continue
        op, s = sc[i]["text"], sc[i + 1]["speaker"]
        ln = norm(s).split()
        if not ln or s in mgmt or is_op(s) or s in seen or ln[-1] not in norm(op).split():
            continue
        # A first turn that is only a greeting is merged with the analyst's following turns.
        parts, k = [sc[i + 1]["text"]], i + 2
        while sum(len(p.split()) for p in parts) < MIN_Q_WORDS and k < n and not is_op(sc[k]["speaker"]):
            if sc[k]["speaker"] == s:
                parts.append(sc[k]["text"])
            k += 1
        pos = op.lower().rfind(ln[-1])
        m = FIRM.search(op[pos:]) if pos >= 0 else None
        seen.add(s)
        analysts.append({"name": s, "firm": m.group(1).strip() if m else None, "first_question": " ".join(parts)})
    if not analysts:
        return None
    names = {a["name"] for a in analysts}
    turns = {}
    for x in sc[start:]:
        if x["speaker"] in names:
            turns.setdefault(x["speaker"], []).append(x["text"])
    fmt = lambda seg: "\n".join(f"{x['speaker']}: {x['text']}" for x in seg)
    return {"prepared": fmt(sc[:start]), "qa": fmt(sc[start:]), "analysts": analysts, "analyst_turns": turns}


def main(path, out_dir, min_date="2022-07-01"):
    os.makedirs(out_dir, exist_ok=True)
    f = pq.ParquetFile(path)
    n = 0
    with open(os.path.join(out_dir, "calls.jsonl"), "w") as out:
        for rg in range(f.metadata.num_row_groups):
            tb = f.read_row_group(rg, columns=["symbol", "year", "quarter", "date", "company_name", "structured_content"])
            for row in tb.to_pylist():
                d = str(row["date"])[:10]
                if d < min_date:
                    continue
                p = parse(row["structured_content"])
                if p is None:
                    continue
                p.update(symbol=row["symbol"], year=row["year"], quarter=row["quarter"], date=d, company=row["company_name"])
                out.write(json.dumps(p) + "\n")
                n += 1
            del tb
    print("parsed calls:", n)


if __name__ == "__main__":
    main(*sys.argv[1:])
