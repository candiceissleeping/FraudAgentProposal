"""Label where each analyst question on an earnings call comes from.

Usage: python classify_sources.py <calls_dir> <run_dir> [workers=3] [pass_name=p1]
<calls_dir> holds the files written by split_calls.py. One model call per earnings call (no tools, no internet).
Writes <run_dir>/<pass_name>/<SYMBOL>_<date>.json. Every anchor the model quotes is checked against the transcript.
"""
import concurrent.futures as cf
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analyst_questions"))
import run_pilot as rp  # noqa: E402

SYSTEM = """You analyse where analysts' questions on an earnings conference call come from. You receive the
prepared remarks and the Q&A with numbered turns. For every analyst turn marked [QUESTION n], split it into its
separate questions (most turns hold one or two; ignore greetings and thanks) and say what the analyst needed to
know in order to ask each one.

Sources:
R  Today's prepared remarks: the question picks up a statement, number or guidance item that management gave in
   today's prepared remarks. Give "anchor": 5 to 15 consecutive words copied exactly from the prepared remarks.
Q  Earlier in this Q&A: the question picks up something said in an earlier Q&A turn (an answer, or another
   analyst's question), including a follow-up to the answer the analyst has just received. Give "anchor" copied
   exactly from that earlier turn and "anchor_turn", its turn number.
P  The company's own earlier disclosures or actions that today's remarks do not state: previous calls, earlier
   guidance or targets, product launches, filings, investor events.
E  Information from outside the company: competitors, customers, suppliers, regulation, court cases, tariffs and
   other government policy, macroeconomic data, industry news, third-party data. If today's prepared remarks
   already discuss the same outside matter, R is also a source.
A  None of the above: a standing question the analyst could ask on any call (long-term margins, capital
   allocation and the like), or the analyst's own thesis or investors' concerns as the analyst reports them.

A question often draws on several sources. List all of them in "sources" and choose one "primary": the source
without which the question would not have been asked in this form.
"remarks_only": true if an analyst who had only today's prepared remarks and general knowledge of the business,
with no news since the previous call and without hearing the Q&A, could have asked the question in essentially
this form; otherwise false.
For P and E sources give "what": the specific disclosure or event, in at most 20 words. Otherwise null.

Answer with a JSON array only, one element per [QUESTION n] in order:
[{"question": n, "parts": [{"summary": "<the question in at most 25 words>", "primary": "R|Q|P|E|A",
"sources": ["R", ...], "anchor": "<exact words or null>", "anchor_turn": <number or null>,
"what": "<text or null>", "remarks_only": true|false}]}]"""

norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def build_prompt(d):
    qid = {q["turn"]: q["id"] for q in d["questions"]}
    remarks = "\n".join(f"{x['speaker']}: {x['text']}" for x in d["prepared"])
    qa = "\n".join((f"[turn {x['i']}] " + (f"[QUESTION {qid[x['i']]}] " if x["i"] in qid else "")
                    + f"{x['speaker']} ({x['role']}): {x['text']}") for x in d["qa"])
    return (f"Company: {d['company']} ({d['symbol']}). Call date: {d['date']}.\n\n=== PREPARED REMARKS ===\n{remarks}"
            f"\n\n=== Q&A ===\n{qa}\n")


def check(d, parsed):
    """Attach each part to its question and verify quoted anchors against the transcript."""
    remarks = norm(" ".join(x["text"] for x in d["prepared"]))
    by_id = {q["id"]: q for q in d["questions"]}
    rows = []
    for item in parsed:
        q = by_id.get(item.get("question"))
        if not q:
            continue
        for k, p in enumerate(item.get("parts", []), 1):
            a, ok = norm(p.get("anchor") or ""), None
            if p.get("primary") == "R":
                ok = bool(a) and a in remarks
            elif p.get("primary") == "Q":
                earlier = norm(" ".join(x["text"] for x in d["qa"] if x["i"] < q["turn"]))
                ok = bool(a) and a in earlier
            rows.append({"question": q["id"], "part": k, "analyst": q["analyst"], "firm": q["firm"], "order": q["order"],
                         "kind": q["kind"], **{f: p.get(f) for f in ("summary", "primary", "sources", "anchor",
                                                                       "anchor_turn", "what", "remarks_only")},
                         "anchor_verified": ok})
    return rows


def run(path, out_dir):
    d = json.load(open(path))
    name = os.path.basename(path)
    parsed = rp.call_model(SYSTEM, build_prompt(d), os.path.join(out_dir, "raw_" + name))
    rows = check(d, parsed)
    json.dump({"symbol": d["symbol"], "date": d["date"], "n_question_turns": len(d["questions"]), "rows": rows},
              open(os.path.join(out_dir, name), "w"), indent=1)
    return name, len(d["questions"]), len({r["question"] for r in rows}), len(rows)


def main(calls_dir, run_dir, workers="3", pass_name="p1"):
    out_dir = os.path.join(run_dir, pass_name)
    rp.EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run, p, out_dir): p for p in sorted(glob.glob(os.path.join(calls_dir, "*.json")))}
        for f in cf.as_completed(futs):
            try:
                print("done", *f.result(), flush=True)
            except rp.UsageLimit as e:
                print("USAGE LIMIT", e, flush=True)
                for g in futs:
                    g.cancel()
            except Exception as e:
                print("FAILED", futs[f], repr(e)[:300], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
