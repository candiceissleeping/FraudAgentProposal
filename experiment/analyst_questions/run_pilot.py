"""Pilot: predict analysts' first questions before the Q&A, comparing four methods.

A  repeat the previous quarters' actual first questions (no model)
B  one model call, press release only
C  one model call, all inputs in a single prompt
D  four-step pipeline over the same inputs (change detector, thread tracker, analyst profiler, aggregator)

Usage: python run_pilot.py <data_dir> <run_dir> [n_targets] [workers]
Model calls go through the `claude` command line in print mode with all tools disabled.
"""
import concurrent.futures as cf
import json
import os
import random
import re
import subprocess
import sys
import threading

K = 15
HIST_PER_ANALYST = 4
HIST_WORDS = 130
LOCK = threading.Lock()

OUTPUT_SPEC = f"""Return ONLY a JSON array of exactly {K} objects, most likely first, with keys:
"rank" (1-{K}), "question" (one specific question, at most 60 words, phrased as an analyst would ask it),
"topic" (a few words), "evidence" (what in the materials makes this question likely), "likely_asker" (analyst name or null)."""

TASK = """You are helping a company's investor-relations team prepare for its quarterly earnings conference call.
Anticipate the questions sell-side analysts will ask in the Q&A session. The call has not started: you only have
materials that exist before management speaks. Base your predictions on the materials provided."""

SYS_GEN = TASK + "\n\n" + OUTPUT_SPEC

SYS_D1 = TASK + """

Your role in the team: CHANGE DETECTOR. Compare this quarter's earnings press release with what management said last
quarter. List up to 12 items most likely to draw analyst questions: results that break from the recent trend or from
what management said or guided; guidance raised, cut, narrowed or withdrawn; unusual or one-off items; segments,
products or regions accelerating or decelerating; topics management stressed last quarter that are absent now.
Return ONLY a JSON array of objects with keys "item", "what_changed", "why_analysts_would_ask", "evidence"."""

SYS_D2 = TASK + """

Your role in the team: THREAD TRACKER. Read the Q&A sessions of the previous four calls and this quarter's press
release. List up to 12 open threads: topics analysts raised in several quarters; targets, milestones or timelines
management committed to that come due or can now be checked; questions management deflected or answered vaguely;
topics drawing more attention each quarter. Return ONLY a JSON array of objects with keys "thread",
"history" (which quarters, who asked), "status_in_press_release" ("addressed", "partly" or "not addressed", with the
relevant fact), "expected_follow_up" (the question likely to be asked now)."""

SYS_D3 = TASK + """

Your role in the team: ANALYST PROFILER. For each analyst below you get what they asked this company in the previous
four calls and their recent questions at other companies, plus the change detector's findings for this quarter.
For each analyst return their recurring focus and the single question they are most likely to ask this quarter.
Analysts who asked in most recent quarters are likely to ask again. Return ONLY a JSON array of objects with keys
"analyst", "firm", "appearances_last_4", "focus", "likely_question"."""

SYS_D4 = TASK + """

Your role in the team: AGGREGATOR. You receive the change detector's findings, the thread tracker's open threads and
the analyst profiler's per-analyst predictions, plus the press release for checking. Build the final list.
Prefer candidates supported by several independent signals (a notable change AND an open thread AND an analyst who
pursues the topic). Check each candidate against the press release and drop any that it contradicts. Each regular
analyst usually asks about a different subject, so cover the distinct subjects rather than several variants of one.

""" + OUTPUT_SPEC

SYS_JUDGE = """You grade predictions of analyst questions for an earnings call.
ACTUAL questions are what analysts really asked (each is one analyst's first question and may hold several
sub-questions). PREDICTED questions were written before the call.
For every actual question, list the predicted questions that match it, with a level:
2 = specific match: the predicted question asks for substantially the same information as at least one main
    sub-question of the actual question: the same subject (the same product, segment, metric, transaction or issue)
    AND the same angle (for example its outlook, its drivers, its timing, its size). A prepared answer to the
    predicted question would directly answer that sub-question.
1 = topic match: the same specific subject but a different angle, or clearly broader or narrower, so a prepared
    answer would only partly help.
Do not list anything weaker. Sharing only a generic theme (both about "guidance", "margins", "demand" or "capital
allocation" in general, without the same specific subject) is not a match. Be strict and consistent.
Return ONLY JSON: {"matches": [{"actual": <number>, "predicted": [{"rank": <number>, "level": 1 or 2}]}]} with one
entry per actual question, in order; use an empty list when nothing matches."""


class UsageLimit(RuntimeError):
    pass


def call_model(system, user, path):
    """One single-turn model call with no tools; the parsed JSON answer is cached at `path`."""
    if os.path.exists(path):
        return json.load(open(path))["parsed"]
    last = None
    for _ in range(3):
        try:
            r = subprocess.run(
                ["claude", "-p", "--tools", "", "--strict-mcp-config", "--no-session-persistence",
                 "--system-prompt", system, "--output-format", "json"],
                input=user, capture_output=True, text=True, timeout=1500, cwd=EMPTY_CWD,
                env=dict(os.environ, DISABLE_PROMPT_CACHING="1"))  # each prompt is sent once, so caching only adds cost
            out = json.loads(r.stdout)
            if out.get("is_error"):
                if "limit" in str(out.get("result")).lower():  # usage limit reached: stop, do not retry
                    raise UsageLimit(str(out.get("result"))[:200])
                raise RuntimeError(str(out.get("result"))[:300])
            text = re.sub(r"^```(?:json)?|```$", "", out["result"].strip(), flags=re.M).strip()
            starts = [i for i in (text.find("["), text.find("{")) if i >= 0]
            parsed = json.loads(text[min(starts): max(text.rfind("]"), text.rfind("}")) + 1])
            u = out.get("usage", {})
            rec = {"parsed": parsed, "cost_usd": out.get("total_cost_usd"), "models": list(out.get("modelUsage", {})),
                   "input_tokens": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0),
                   "output_tokens": u.get("output_tokens"), "duration_ms": out.get("duration_ms"), "prompt_words": len(user.split())}
            with LOCK:
                json.dump(rec, open(path, "w"), indent=1)
            return parsed
        except UsageLimit:
            raise
        except Exception as e:  # malformed answer or transient failure: retry
            last = e
    raise RuntimeError(f"{path}: {last!r}")


def as_list(preds):
    out = []
    for i, p in enumerate(preds[:K]):
        out.append({"rank": i + 1, "question": str(p.get("question", "")), "topic": p.get("topic"),
                    "evidence": p.get("evidence"), "likely_asker": p.get("likely_asker")})
    return out


def label(c):
    return f"fiscal {c['year']} Q{c['quarter']} (call on {c['date']})"


def build_inputs(t, calls, by_analyst):
    target = calls[(t["symbol"], t["year"], t["quarter"])]
    prior = [calls[(t["symbol"], p["year"], p["quarter"])] for p in t["prior"]]  # most recent first
    head = f"Company: {t['company']} ({t['symbol']})\nUpcoming call: {label(target)}\n"
    press = f"=== EARNINGS PRESS RELEASE FOR THE UPCOMING CALL ===\n{t['press']}\n"
    transcripts = "".join(
        f"=== PREVIOUS CALL TRANSCRIPT: {label(c)} ===\n{c['prepared']}\n{c['qa']}\n" for c in prior)
    seen = {}
    for c in prior:
        for a in c["analysts"]:
            seen.setdefault(a["name"], {"firm": a["firm"], "calls": []})["calls"].append(c)
    order = sorted(seen, key=lambda n: -len(seen[n]["calls"]))
    hist, profile = [], []
    for n in order:
        other = [h for h in by_analyst.get(n, []) if h["date"] < target["date"] and h["symbol"] != t["symbol"]
                 and h["firm"] == seen[n]["firm"]]
        other = sorted(other, key=lambda h: h["date"], reverse=True)[:HIST_PER_ANALYST]
        other_txt = "".join(f"  - at {h['company']} ({h['date']}): {' '.join(h['q'].split()[:HIST_WORDS])}\n" for h in other)
        hist.append(f"{n} ({seen[n]['firm']}), asked in {len(seen[n]['calls'])} of the last 4 calls. "
                    f"Recent questions at other companies:\n{other_txt or '  (none in the data)\n'}")
        own = "".join(f"  - {label(c)}: {' '.join(c['analyst_turns'].get(n, []))}\n" for c in seen[n]["calls"])
        profile.append(f"## {n} ({seen[n]['firm']}), asked in {len(seen[n]['calls'])} of the last 4 calls\n"
                       f"At this company:\n{own}At other companies:\n{other_txt or '  (none in the data)\n'}")
    actual = [a for a in target["analysts"] if len(a["first_question"].split()) >= 15]
    baseline = [a["first_question"] for c in prior[:2] for a in c["analysts"] if len(a["first_question"].split()) >= 15][:K]
    return {
        "actual": actual, "baseline": baseline,
        "B": head + press,
        "C": head + press + transcripts + "=== ANALYSTS WHO ASKED IN THE PREVIOUS FOUR CALLS ===\n" + "\n".join(hist),
        "D1": head + press + f"=== LAST QUARTER'S PREPARED REMARKS: {label(prior[0])} ===\n{prior[0]['prepared']}\n",
        "D2": head + press + "".join(f"=== Q&A SESSION: {label(c)} ===\n{c['qa']}\n" for c in prior),
        "D3": head + "=== ANALYSTS ===\n" + "\n".join(profile),
        "D4": head + press,
    }


def run_target(t, calls, by_analyst, run_dir):
    d = os.path.join(run_dir, t["symbol"])
    os.makedirs(d, exist_ok=True)
    x = build_inputs(t, calls, by_analyst)
    preds = {"A": [{"rank": i + 1, "question": q} for i, q in enumerate(x["baseline"])]}
    preds["B"] = as_list(call_model(SYS_GEN, x["B"], os.path.join(d, "gen_B.json")))
    preds["C"] = as_list(call_model(SYS_GEN, x["C"], os.path.join(d, "gen_C.json")))
    d1 = call_model(SYS_D1, x["D1"], os.path.join(d, "gen_D1.json"))
    d2 = call_model(SYS_D2, x["D2"], os.path.join(d, "gen_D2.json"))
    findings = "=== CHANGE DETECTOR FINDINGS ===\n" + json.dumps(d1, indent=1) + "\n"
    d3 = call_model(SYS_D3, x["D3"] + "\n" + findings, os.path.join(d, "gen_D3.json"))
    agg = (x["D4"] + findings + "=== THREAD TRACKER OPEN THREADS ===\n" + json.dumps(d2, indent=1)
           + "\n=== ANALYST PROFILER PREDICTIONS ===\n" + json.dumps(d3, indent=1) + "\n")
    preds["D"] = as_list(call_model(SYS_D4, agg, os.path.join(d, "gen_D4.json")))
    actual_txt = "".join(f"[{i + 1}] {a['first_question']}\n\n" for i, a in enumerate(x["actual"]))
    judged = {}
    for m, p in preds.items():
        user = (f"Company: {t['company']}\n\nACTUAL QUESTIONS\n{actual_txt}\nPREDICTED QUESTIONS\n"
                + "".join(f"({q['rank']}) {q['question']}\n" for q in p))
        judged[m] = call_model(SYS_JUDGE, user, os.path.join(d, f"judge_{m}.json"))
    json.dump({"target": {k: t[k] for k in ("symbol", "company", "year", "quarter", "date")},
               "actual": x["actual"], "predictions": preds, "judged": judged,
               "prompt_words": {k: len(x[k].split()) for k in ("B", "C", "D1", "D2", "D3")}},
              open(os.path.join(d, "result.json"), "w"), indent=1)
    return t["symbol"]


def main(data_dir, run_dir, n_targets="30", workers="6"):
    global EMPTY_CWD
    EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(EMPTY_CWD, exist_ok=True)
    targets = json.load(open(os.path.join(data_dir, "targets.json")))["targets"][: int(n_targets)]
    need = {(t["symbol"], k["year"], k["quarter"]) for t in targets for k in [t] + t["prior"]}
    calls, by_analyst = {}, {}
    for line in open(os.path.join(data_dir, "calls.jsonl")):
        c = json.loads(line)
        for a in c["analysts"]:
            if len(a["first_question"].split()) >= 15:
                by_analyst.setdefault(a["name"], []).append({"date": c["date"], "symbol": c["symbol"], "company": c["company"],
                                                             "firm": a["firm"], "q": a["first_question"]})
        key = (c["symbol"], c["year"], c["quarter"])
        if key in need:
            calls[key] = c
    for t in targets:
        t["press"] = open(os.path.join(data_dir, "press", t["symbol"] + ".txt")).read()
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run_target, t, calls, by_analyst, run_dir): t["symbol"] for t in targets}
        for f in cf.as_completed(futs):
            try:
                print("done", f.result(), flush=True)
            except Exception as e:
                print("FAILED", futs[f], repr(e)[:300], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
