"""Split earnings-call transcripts into prepared remarks and Q&A, and number every analyst question.

Usage: python split_calls.py <transcripts.parquet> <out_dir> <SYMBOL,SYMBOL,...> [calls_per_company=4]
Takes each company's most recent calls. Writes <out_dir>/<SYMBOL>_<date>.json with
  prepared: [{speaker, text}]            management's remarks before the Q&A
  qa:       [{i, speaker, role, text}]   role is operator, management or analyst
  questions:[{id, turn, analyst, firm, order, kind, text}]
kind is "first" for an analyst's opening question and "follow_up" for later turns by the same analyst in the
same slot; analyst turns under MIN_WORDS words without a question mark (thanks, greetings) are kept in qa but are
not questions.
"""
import json
import os
import re
import sys

import pyarrow.parquet as pq

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analyst_questions"))
from build_data import FIRM, is_op, norm  # noqa: E402

MIN_WORDS = 12


def split(sc):
    ops = [i for i, x in enumerate(sc) if i >= 2 and is_op(x["speaker"])]
    # Some transcripts replace the operator's words with "[Operator instructions]"; fall back to the first operator turn.
    start = next((i for i in ops if re.search("question|operator instructions", sc[i]["text"], re.I)), ops[0])
    mgmt = {x["speaker"] for x in sc[:start] if not is_op(x["speaker"])}
    qa, questions, firm, order, current = [], [], {}, 0, None
    last_op = ""
    for i, x in enumerate(sc[start:]):
        s = x["speaker"]
        if "," in s and s not in mgmt and not is_op(s):  # "Name, Firm" given as the speaker label
            s, firm_in_label = [p.strip() for p in s.split(",", 1)]
            firm.setdefault(s, firm_in_label)
        if is_op(s):
            role, last_op = "operator", x["text"]
        elif s in mgmt:
            role = "management"
        else:
            role = "analyst"
            ln = norm(s).split()
            if s != current:
                order += 1
                current = s
                pos = last_op.lower().rfind(ln[-1]) if ln else -1
                m = FIRM.search(last_op[pos:]) if pos >= 0 else None
                firm[s] = m.group(1).strip() if m else firm.get(s)
                first = True
            n_words = len(x["text"].split())
            if n_words >= MIN_WORDS or ("?" in x["text"] and n_words >= 5):
                questions.append({"id": len(questions) + 1, "turn": i, "analyst": s, "firm": firm.get(s),
                                  "order": order, "kind": "first" if first else "follow_up", "text": x["text"]})
                first = False
        qa.append({"i": i, "speaker": s, "role": role, "text": x["text"]})
    return {"prepared": [{"speaker": x["speaker"], "text": x["text"]} for x in sc[:start]], "qa": qa,
            "questions": questions}


def main(parquet, out_dir, symbols, n="4"):
    os.makedirs(out_dir, exist_ok=True)
    t = pq.read_table(parquet).to_pandas()
    for sym in symbols.split(","):
        for _, r in t[t.symbol == sym].sort_values("date").tail(int(n)).iterrows():
            d = split([dict(x) for x in r["structured_content"]])
            d.update(symbol=sym, company=r["company_name"], year=int(r["year"]), quarter=int(r["quarter"]),
                     date=str(r["date"])[:10])
            json.dump(d, open(os.path.join(out_dir, f"{sym}_{d['date']}.json"), "w"), indent=1)
            words = lambda seg: sum(len(x["text"].split()) for x in seg)
            print(sym, d["date"], f"FY{d['year']} Q{d['quarter']}", "remarks", words(d["prepared"]), "words; Q&A",
                  words(d["qa"]), "words; analysts", len({q['analyst'] for q in d['questions']}), "questions",
                  len(d["questions"]), "of which follow-ups", sum(q["kind"] == "follow_up" for q in d["questions"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
