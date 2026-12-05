"""Designed agent (v2) for FinLongDocQA: a planned solver followed by an independent checker.

  python -m experiment.finlongdocqa.agent2 run [--subset subset.csv] [--workers 4] [--limit N]

v1 (pilot.py, arm `agent`) is one free-form session: "search the file, use python, answer".
v2 keeps the same model, the same system prompt, the same tools and the same answer-format sentence, and changes
only the process:
  Solver   plan the formula and the quantities it needs -> locate every quantity (page, period, unit scale; note
           competing candidates, and whether the report states the asked metric itself) -> compute in python ->
           check the form of the answer against the question's wording. Returns structured JSON.
  Checker  a second session with a fresh context gets the question and the solver's JSON, re-locates each
           operand in the report, looks for a more literal reading, recomputes, and either confirms or revises.
The final answer is the checker's. The solver's own answer is kept so the checker's effect can be measured.

No rule in the prompts was taken from the benchmark's gold answers (e.g. no "prefer rounded figures from the
narrative"): the steps are generic good practice for reading financial statements.
"""
import argparse
import concurrent.futures as cf
import json
import os

import pandas as pd

from ..docfinqa import pilot as dq
from ..edinet import llm
from . import pilot as P

FILE = ("The company's annual report (SEC Form 10-K) for that year is in the file report.md in the current "
        "directory ({n:,} characters, {pages} pages marked by '# Page N' headings - too long to read in one go). "
        "Use Grep and Read to search it and run python3 (Bash tool) for arithmetic. Do not use any other source.\n\n")
P_SOLVER = (P.HEAD + FILE + "Question: {q}\n\nWork through these steps.\n"
            "1. Plan. Write the formula the question asks for and list every quantity it needs, each with the period "
            "or date it refers to. Note the form of the answer the wording asks for: a ratio, a percentage, a "
            "per-unit amount, and any unit it names (for example 'in millions').\n"
            "2. Locate. For each quantity, search report.md and read the lines around each hit to confirm what the "
            "figure is: its period, its unit scale (thousands, millions or billions - check the table header) and the "
            "'# Page N' it is on. Also search for whether the report states the asked metric itself. If a quantity "
            "appears in more than one place with different values or definitions (declared vs paid, period-end vs "
            "average, consolidated vs segment, exact vs rounded), write down each candidate.\n"
            "3. Choose. Use the candidates that match the question's wording most literally, and say why.\n"
            "4. Compute. Do the arithmetic in python3 with the unit scales written out.\n"
            "5. Check the form. Make sure the result is in the form and unit the question asks for.\n\n"
            'When you are done, respond with a JSON object in a ```json block with these keys: "formula"; "operands" '
            '(a list of objects with "name", "value", "unit", "period", "page"); "alternatives" (other candidate '
            'readings you rejected, each with the answer it would give; may be empty); "reasoning" (brief); and '
            '"answer" (the final number only, rounded to two decimal places; a percentage is given in percent without '
            "the % sign, e.g. 12.81; no currency symbols, units or words).")
P_CHECKER = (P.HEAD + FILE + "Question: {q}\n\nAnother analyst answered this question from the report. Their work is "
             "below. Check it independently before it is released.\n\n<their_work>\n{work}\n</their_work>\n\n"
             "1. Re-locate each operand in report.md and confirm its value, period, unit scale and page.\n"
             "2. Search for whether the report states the asked metric itself, or holds a figure that matches the "
             "question's wording more literally than the one used.\n"
             "3. Recompute the answer in python3.\n"
             "4. Check the form of the answer against the question's wording (ratio or percentage, per-unit amount, "
             "unit scale).\n"
             "Change the answer only if you find a concrete error: a wrong figure, a wrong period, a wrong scale, an "
             "arithmetic slip, or a clearly more literal reading of the question. Otherwise confirm it.\n\n"
             'When you are done, respond with a JSON object in a ```json block with these keys: "checks" (what you '
             'verified, briefly); "verdict" ("confirm" or "revise"); "reasoning" (brief; if you revise, what was '
             'wrong); and "answer" (the final number only, rounded to two decimal places; a percentage is given in '
             "percent without the % sign, e.g. 12.81; no currency symbols, units or words).")


def session(prompt, raw, doc):
    ev, err = dq.call(prompt, raw, dq.AGENT_FLAGS, {"report.md": doc})
    v = llm.verify(ev)
    return v, llm.extract_json(v["answer"]) or {}, dq.tool_calls(ev), err


def run(subset, workers, limit=None, name="agent2"):
    sub = pd.read_csv(f"{P.OUT}/{subset}", dtype={"id": str, "year": str}).to_dict("records")[:limit]
    out_dir = f"{P.OUT}/{name}" if subset == "subset.csv" else f"{P.OUT}/{subset[:-4]}/{name}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["id"]] = r

    def one(row):
        doc = P.report_text(row["company"], row["year"])
        f = dict(company=row["company"], year=row["year"], q=row["question"], n=len(doc), pages=len(P.pages(doc)))
        rec = {"id": row["id"], "arm": name, "gold": row["gold"]}
        try:
            for attempt in (1, 2):
                v1, j1, t1, _ = session(P_SOLVER.format(**f), f"{out_dir}/raw/{row['id']}_solver.jsonl", doc)
                if v1["completed"] and j1.get("answer") is not None:
                    break
            work = json.dumps({k: j1.get(k) for k in ("formula", "operands", "alternatives", "reasoning", "answer")},
                              ensure_ascii=False, indent=1)
            v2, j2, t2, _ = session(P_CHECKER.format(work=work, **f), f"{out_dir}/raw/{row['id']}_checker.jsonl", doc)
            final = j2.get("answer") if (v2["completed"] and j2.get("answer") is not None) else j1.get("answer")
            rec.update(answer=final, solver_answer=j1.get("answer"), verdict=j2.get("verdict"),
                       reasoning=j2.get("reasoning"), solver_reasoning=j1.get("reasoning"),
                       n_alternatives=len(j1.get("alternatives") or []), completed=v1["completed"] and v2["completed"],
                       num_turns=(v1["num_turns"] or 0) + (v2["num_turns"] or 0),
                       cost_usd=(v1["cost_usd"] or 0) + (v2["cost_usd"] or 0),
                       input_tokens=(v1["input_tokens"] or 0) + (v2["input_tokens"] or 0),
                       duration_ms=(v1["duration_ms"] or 0) + (v2["duration_ms"] or 0),
                       served_models=sorted(set(v1["served_models"]) | set(v2["served_models"])),
                       n_tool_calls=len(t1) + len(t2), tool_calls=t1 + t2, offline_all_pass=False)
        except Exception as ex:
            rec.update(error=repr(ex)[:200])
        return rec

    todo = [r for r in sub if (done.get(r["id"]) or {}).get("answer") is None]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    with open(path, "w", encoding="utf-8") as fh:
        for r in sub:
            if r["id"] in done:
                fh.write(json.dumps(done[r["id"]], ensure_ascii=False) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--subset", default="subset.csv")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    run(a.subset, a.workers, a.limit)
