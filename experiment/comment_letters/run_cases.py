"""Small test: predict the SEC staff's comments on a Form 10-K.

LLM    one model call with the whole 10-K and the earnings press release in the prompt
AGENT  one model with read and search tools over the same documents split into files, plus a library of
       comment letters the staff sent to other companies before this 10-K was filed
NAME   baseline: one model call that is given only the company's name, industry and 10-K filing date, no documents
None has internet access. A model judge then matches predictions to the comments actually issued.

Usage: python run_cases.py <data_dir> <run_dir> [workers] [methods]
methods: comma-separated, default LLM,AGENT,NAME. Methods not listed keep the predictions already in
<run_dir>/<SYMBOL>/result.json; NAME needs only case.json and comments.txt in the case directory.
"""
import concurrent.futures as cf
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analyst_questions"))
from comments import count_comments  # noqa: E402
import run_agent as ra  # noqa: E402
import run_pilot as rp  # noqa: E402

PART_WORDS = 4000

ROLE = """You are an experienced reviewer in the SEC Division of Corporation Finance. The staff is reviewing this
company's annual report on Form 10-K under its regular review program. Predict the comments the staff will include in
its first comment letter to the company. Staff letters on annual reports are short: usually one to five comments, each
about a specific disclosure, asking the company to explain, justify or revise it."""

TASK = ROLE + """ Base your predictions on the
materials provided."""

OUTPUT_KEYS = """Return ONLY a JSON array of at most 10 objects, most likely first, with keys:
"rank", "location" (the section or note of the 10-K the comment addresses), "issue" (a few words),
"comment" (the comment as the staff would write it, at most 80 words), "basis" (the rule, standard or guidance),
"evidence" """

OUTPUT = OUTPUT_KEYS + "(what in the filing prompts the comment)."

SYS_LLM = TASK + "\n\n" + OUTPUT

SYS_NAME = ROLE + """ You have not been given the
filing or any other document: you know only the company's name, its industry and the date the 10-K was filed. Predict
from what you know about the company, its industry and the matters the staff has been raising in its reviews.

""" + OUTPUT_KEYS + "(why you expect this comment)."

SYS_AGENT = TASK + """

You have no internet access. A local library in the current directory can be used with the Read, Grep and Glob tools:
- 10k/contents.txt: the headings found in each part of the 10-K
- 10k/part_NN.txt: the 10-K in order, split into parts
- press_release.txt: the earnings press release issued before the 10-K
- precedents_index.txt: comment letters the staff sent to other companies before this 10-K was filed
  (date, symbol, company, industry, number of comments), newest first
- precedents/: those letters, named DATE_SYMBOL.txt
Use only files under the current directory.

Before answering you MUST complete this research, in order:
1. Read 10k/contents.txt, then read the parts covering management's discussion and analysis (including critical
   accounting estimates and any non-GAAP measures), the segment note, the revenue note, and anything unusual this year.
2. Read precedents_index.txt, then read at least 6 precedent letters: the most recent ones sent to companies in the
   same or similar industries, and a few of the most recent overall, to learn what the staff is currently asking
   about and how it words its comments.
3. For each recurring staff issue you found, check this company's 10-K (and the press release, for non-GAAP measures)
   for the same weakness, using Grep and Read.
Then write the final list. Your final message must be only the answer.

""" + OUTPUT

SYS_JUDGE = """You grade predictions of SEC staff comments on a company's Form 10-K.
ACTUAL comments are the numbered comments the staff really issued. PREDICTED comments were written beforehand.
For every actual comment, list the predicted comments that match it, with a level:
2 = specific match: the same disclosure (the same section, note, measure or item) AND the same concern or request,
    so that a response prepared for the predicted comment would directly answer the actual comment.
1 = partial match: the same disclosure area but a different concern, or the same concern about a different disclosure.
Do not list anything weaker. Sharing only a broad theme (both about "revenue", "segments" or "non-GAAP" in general)
is not a match. Be strict and consistent.
Return ONLY JSON: {"matches": [{"actual": <number>, "predicted": [{"rank": <number>, "level": 1 or 2}]}]} with one
entry per actual comment, in order; use an empty list when nothing matches."""


def build_library(case, case_dir, letters_path, lib):
    os.makedirs(os.path.join(lib, "10k"), exist_ok=True)
    os.makedirs(os.path.join(lib, "precedents"), exist_ok=True)
    tenk = open(os.path.join(case_dir, "tenk.txt")).read()
    open(os.path.join(lib, "press_release.txt"), "w").write(open(os.path.join(case_dir, "press_release.txt")).read())
    parts, cur, n = [], [], 0
    for line in tenk.split("\n"):
        cur.append(line)
        n += len(line.split())
        if n >= PART_WORDS:
            parts.append("\n".join(cur))
            cur, n = [], 0
    if cur:
        parts.append("\n".join(cur))
    contents = []
    for i, p in enumerate(parts, 1):
        open(os.path.join(lib, "10k", f"part_{i:02d}.txt"), "w").write(p)
        heads = [h.strip()[:90] for h in re.findall(r"(?mi)^\s*((?:item\s+\d+[a-c]?\b|note\s+\d+\b|\d{1,2}\.\s+[A-Z][A-Za-z]).{0,80})$", p)]
        contents.append(f"part_{i:02d}.txt: " + ("; ".join(dict.fromkeys(heads)) or "(no headings detected)"))
    open(os.path.join(lib, "10k", "contents.txt"), "w").write("\n".join(contents) + "\n")
    index = []
    for line in open(letters_path):
        x = json.loads(line)
        if x["date"] >= case["tenk_filed"] or re.search(r"completed our review", x["text"], re.I):
            continue
        ncom = count_comments(x["text"])
        if ncom == 0:
            continue
        open(os.path.join(lib, "precedents", f"{x['date']}_{x['symbol']}.txt"), "w").write(re.sub(r"\n\s*\n+", "\n", x["text"]))
        index.append(f"{x['date']} | {x['symbol']} | {x['company']} | {x['sic']} | {ncom} comments")
    open(os.path.join(lib, "precedents_index.txt"), "w").write("\n".join(sorted(index, reverse=True)) + "\n")
    return len(parts), len(index)


def as_list(preds):
    return [{"rank": i + 1, **{k: p.get(k) for k in ("location", "issue", "comment", "basis", "evidence")}}
            for i, p in enumerate(preds[:10])]


def run_case(sym, data_dir, run_dir, methods):
    case_dir = os.path.join(data_dir, "cases", sym)
    case = json.load(open(os.path.join(case_dir, "case.json")))
    d = os.path.join(run_dir, sym)
    os.makedirs(d, exist_ok=True)
    res_path = os.path.join(d, "result.json")
    res = json.load(open(res_path)) if os.path.exists(res_path) else {"predictions": {}, "judged": {}}
    preds, judged = res["predictions"], res["judged"]
    actual = open(os.path.join(case_dir, "comments.txt")).read()
    res.update(case=case, actual=actual)
    head = f"Company: {case['company']} ({sym}), industry: {case['industry']}\nForm 10-K filed {case['tenk_filed']}\n"
    if "LLM" in methods:
        llm_user = (head + "=== FORM 10-K ===\n" + open(os.path.join(case_dir, "tenk.txt")).read()
                    + "\n=== EARNINGS PRESS RELEASE ===\n" + open(os.path.join(case_dir, "press_release.txt")).read())
        preds["LLM"] = as_list(rp.call_model(SYS_LLM, llm_user, os.path.join(d, "gen_LLM.json")))
    if "AGENT" in methods:
        lib = os.path.abspath(os.path.join(run_dir, "_library", sym))
        n_parts, n_prec = build_library(case, case_dir, os.path.join(data_dir, "letters.jsonl"), lib)
        rec = ra.run_agent(SYS_AGENT, head, lib, os.path.join(d, "gen_AGENT.json"))
        preds["AGENT"] = as_list(rec["parsed"])
        res.update(library={"tenk_parts": n_parts, "precedent_letters": n_prec}, agent_tool_calls=len(rec["tool_calls"]))
    if "NAME" in methods:
        preds["NAME"] = as_list(rp.call_model(SYS_NAME, head, os.path.join(d, "gen_NAME.json")))
    for m, p in preds.items():
        # Judge a method that was just run, and judge again when the number of actual comments has changed.
        if m in methods or len(judged.get(m, {}).get("matches", [])) != case["n_comments"]:
            user = (f"Company: {case['company']}\nThe staff letter contains {case['n_comments']} numbered comments.\n\n"
                    f"ACTUAL COMMENTS\n{actual}\n\nPREDICTED COMMENTS\n"
                    + "".join(f"({q['rank']}) [{q['location']}] {q['comment']}\n" for q in p))
            judged[m] = rp.call_model(SYS_JUDGE, user, os.path.join(d, f"judge_{m}.json"))
    json.dump(res, open(res_path, "w"), indent=1)
    return sym


def main(data_dir, run_dir, workers="3", methods="LLM,AGENT,NAME"):
    rp.EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    syms = sorted(os.listdir(os.path.join(data_dir, "cases")))
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run_case, s, data_dir, run_dir, methods.split(",")): s for s in syms}
        for f in cf.as_completed(futs):
            try:
                print("done", f.result(), flush=True)
            except rp.UsageLimit as e:
                print("USAGE LIMIT", futs[f], e, flush=True)
                for g in futs:
                    g.cancel()
            except Exception as e:
                print("FAILED", futs[f], repr(e)[:300], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
