"""Layered experiment: predict analysts' first questions right after management's prepared remarks.

Four conditions, each adding to the one before:
L1  the call's prepared remarks only
L2  + this quarter's earnings press release
L3  + the Q&A sessions of the previous four calls, all in one prompt
L4  the same inputs as L3, processed in four steps (listener, thread tracker, analyst profiler, aggregator)

Usage: python run_layers.py <data_dir> <run_dir> <SYMBOL,SYMBOL,...|all> [workers]
Model calls have no tools and no internet access.
"""
import concurrent.futures as cf
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_pilot as rp  # noqa: E402

TASK = """You are helping a company's investor-relations team during its quarterly earnings conference call.
Management has just finished its prepared remarks and the Q&A session is about to begin. The analysts follow the
company closely and have read the materials. Predict the questions they will ask. Base your predictions on the
materials provided."""

SYS_GEN = TASK + "\n\n" + rp.OUTPUT_SPEC

SYS_S1 = TASK + """

Your role in the team: LISTENER. Compare today's prepared remarks with the earnings press release. List up to 12
items most likely to draw questions: numbers or guidance in the release that management did not explain or only
touched on; new claims, targets or initiatives stated without detail; results that break from the trend; hedged or
cautious wording; unusual or one-off items. Return ONLY a JSON array of objects with keys "item",
"what_was_said_or_left_out", "why_analysts_would_ask", "evidence"."""

SYS_S2 = TASK + """

Your role in the team: THREAD TRACKER. Read the Q&A sessions of the previous four calls and today's prepared
remarks. List up to 12 open threads: topics analysts raised in several quarters; targets, milestones or timelines
management committed to that come due or can now be checked; questions management deflected or answered vaguely.
Return ONLY a JSON array of objects with keys "thread", "history" (which quarters, who asked),
"status_in_todays_remarks" ("addressed", "partly" or "not addressed", with the relevant fact),
"expected_follow_up" (the question likely to be asked now)."""

SYS_S3 = TASK + """

Your role in the team: ANALYST PROFILER. For each analyst below you get what they asked this company in the previous
four calls, plus the listener's findings for today. For each analyst return their recurring focus and the single
question they are most likely to ask today. Analysts who asked in most recent quarters are likely to ask again.
Return ONLY a JSON array of objects with keys "analyst", "firm", "appearances_last_4", "focus", "likely_question"."""

SYS_S4 = TASK + """

Your role in the team: AGGREGATOR. You receive the listener's findings, the thread tracker's open threads and the
analyst profiler's per-analyst predictions, plus today's prepared remarks and the press release for checking.
Build the final list. Prefer candidates supported by several independent signals. Drop candidates that the prepared
remarks already answered in full. Each regular analyst usually asks about a different subject, so cover the distinct
subjects rather than several variants of one.

""" + rp.OUTPUT_SPEC


def run_target(t, calls, run_dir):
    d = os.path.join(run_dir, t["symbol"])
    os.makedirs(d, exist_ok=True)
    target = calls[(t["symbol"], t["year"], t["quarter"])]
    prior = [calls[(t["symbol"], p["year"], p["quarter"])] for p in t["prior"]]
    head = f"Company: {t['company']} ({t['symbol']})\nCall: {rp.label(target)}\n"
    remarks = f"=== TODAY'S PREPARED REMARKS ===\n{target['prepared']}\n"
    press = f"=== EARNINGS PRESS RELEASE FOR THIS QUARTER ===\n{t['press']}\n"
    past_qa = "".join(f"=== Q&A SESSION OF A PREVIOUS CALL: {rp.label(c)} ===\n{c['qa']}\n" for c in prior)
    seen = {}
    for c in prior:
        for a in c["analysts"]:
            seen.setdefault(a["name"], {"firm": a["firm"], "calls": []})["calls"].append(c)
    profile = "\n".join(
        f"## {n} ({v['firm']}), asked in {len(v['calls'])} of the last 4 calls\n"
        + "".join(f"  - {rp.label(c)}: {' '.join(c['analyst_turns'].get(n, []))}\n" for c in v["calls"])
        for n, v in sorted(seen.items(), key=lambda kv: -len(kv[1]["calls"])))
    prompts = {"L1": head + remarks, "L2": head + remarks + press, "L3": head + remarks + press + past_qa}
    path = lambda name: os.path.join(d, name + ".json")
    preds = {m: rp.as_list(rp.call_model(SYS_GEN, prompts[m], path("gen_" + m))) for m in ("L1", "L2", "L3")}
    s1 = rp.call_model(SYS_S1, head + remarks + press, path("gen_S1"))
    s2 = rp.call_model(SYS_S2, head + remarks + past_qa, path("gen_S2"))
    findings = "=== LISTENER FINDINGS ===\n" + json.dumps(s1, indent=1) + "\n"
    s3 = rp.call_model(SYS_S3, head + "=== ANALYSTS ===\n" + profile + "\n" + findings, path("gen_S3"))
    agg = (head + remarks + press + findings + "=== THREAD TRACKER OPEN THREADS ===\n" + json.dumps(s2, indent=1)
           + "\n=== ANALYST PROFILER PREDICTIONS ===\n" + json.dumps(s3, indent=1) + "\n")
    preds["L4"] = rp.as_list(rp.call_model(SYS_S4, agg, path("gen_S4")))
    actual = [a for a in target["analysts"] if len(a["first_question"].split()) >= 15]
    actual_txt = "".join(f"[{i + 1}] {a['first_question']}\n\n" for i, a in enumerate(actual))
    judged = {}
    for m, p in preds.items():
        user = (f"Company: {t['company']}\n\nACTUAL QUESTIONS\n{actual_txt}\nPREDICTED QUESTIONS\n"
                + "".join(f"({q['rank']}) {q['question']}\n" for q in p))
        judged[m] = rp.call_model(rp.SYS_JUDGE, user, path("judge_" + m))
    json.dump({"target": {k: t[k] for k in ("symbol", "company", "year", "quarter", "date")}, "actual": actual,
               "predictions": preds, "judged": judged, "prompt_words": {k: len(v.split()) for k, v in prompts.items()}},
              open(os.path.join(d, "result.json"), "w"), indent=1)
    return t["symbol"]


def main(data_dir, run_dir, symbols, workers="3"):
    rp.EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    targets = json.load(open(os.path.join(data_dir, "targets.json")))["targets"]
    if symbols != "all":
        targets = [t for t in targets if t["symbol"] in symbols.split(",")]
    need = {(t["symbol"], k["year"], k["quarter"]) for t in targets for k in [t] + t["prior"]}
    calls = {}
    for line in open(os.path.join(data_dir, "calls.jsonl")):
        c = json.loads(line)
        if (c["symbol"], c["year"], c["quarter"]) in need:
            calls[(c["symbol"], c["year"], c["quarter"])] = c
    for t in targets:
        t["press"] = open(os.path.join(data_dir, "press", t["symbol"] + ".txt")).read()
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run_target, t, calls, run_dir): t["symbol"] for t in targets}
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
