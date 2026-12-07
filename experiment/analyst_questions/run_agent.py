"""Simple agent: one model with read and search tools over a local, point-in-time library (no internet).

The agent is given the call's prepared remarks and may look things up before answering:
  today/press_release.txt   this quarter's earnings press release
  company_history/          the company's previous four calls
  other_companies/          other companies' calls held in the 100 days before the target call
  analysts.txt              analysts who asked in the previous four calls
Nothing dated on or after the target call is placed in the library, except today's remarks and press release.

Usage: python run_agent.py <data_dir> <run_dir> <SYMBOL,SYMBOL,...> [workers]
Results are added to <run_dir>/<SYMBOL>/result.json (written by run_layers.py) under the key "AG".
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_pilot as rp  # noqa: E402

WINDOW_DAYS = 100

SYS_AGENT = """You are helping a company's investor-relations team during its quarterly earnings conference call.
Management has just finished its prepared remarks and the Q&A session is about to begin. The analysts follow the
company closely. Predict the questions they will ask.

You have no internet access. You can look things up in a local library in the current directory with the Read, Grep
and Glob tools:
- today/press_release.txt: this quarter's earnings press release
- company_history/: this company's previous four calls (prepared remarks and Q&A in separate files)
- other_companies/: transcripts of other companies' earnings calls from the last 100 days, named DATE_SYMBOL_Company.txt.
  Lines look like "Speaker Name: text", so an analyst's questions elsewhere can be found by searching for their name.
  Useful for competitors' and customers' recent results and for issues analysts are raising across the industry.
- analysts.txt: analysts who asked questions in this company's previous four calls
Use only files under the current directory. Thorough preparation usually covers the press release, the recent Q&A
sessions, what competitors, customers and suppliers reported in recent weeks, and what the regular analysts have been
asking at other companies. You may use up to about 25 tool calls. Your final message must be only the answer.

""" + rp.OUTPUT_SPEC


def safe(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s or "").strip("_")


def build_library(t, calls_path, press, lib):
    os.makedirs(os.path.join(lib, "today"), exist_ok=True)
    os.makedirs(os.path.join(lib, "company_history"), exist_ok=True)
    os.makedirs(os.path.join(lib, "other_companies"), exist_ok=True)
    open(os.path.join(lib, "today", "press_release.txt"), "w").write(press)
    prior = {(p["year"], p["quarter"]) for p in t["prior"]}
    lo = (dt.date.fromisoformat(t["date"]) - dt.timedelta(days=WINDOW_DAYS)).isoformat()
    target, seen = None, {}
    for line in open(calls_path):
        c = json.loads(line)
        if c["symbol"] == t["symbol"]:
            if (c["year"], c["quarter"]) == (t["year"], t["quarter"]):
                target = c
            elif (c["year"], c["quarter"]) in prior:
                base = os.path.join(lib, "company_history", f"{c['date']}_fiscal{c['year']}Q{c['quarter']}")
                open(base + "_prepared_remarks.txt", "w").write(c["prepared"])
                open(base + "_qa.txt", "w").write(c["qa"])
                for a in c["analysts"]:
                    seen.setdefault(a["name"], [a["firm"], 0])[1] += 1
        elif lo <= c["date"] < t["date"]:
            name = f"{c['date']}_{c['symbol']}_{safe(c['company'])}.txt"
            open(os.path.join(lib, "other_companies", name), "w").write(c["prepared"] + "\n" + c["qa"])
    open(os.path.join(lib, "analysts.txt"), "w").write(
        "".join(f"{n} ({v[0]}): asked in {v[1]} of the last 4 calls\n" for n, v in sorted(seen.items(), key=lambda kv: -kv[1][1])))
    return target


def run_agent(system, user, lib, path):
    if os.path.exists(path):
        return json.load(open(path))
    r = subprocess.run(
        ["claude", "-p", "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob", "--strict-mcp-config",
         "--no-session-persistence", "--system-prompt", system, "--output-format", "stream-json", "--verbose"],
        input=user, capture_output=True, text=True, timeout=2400, cwd=lib)
    tools, final = [], None
    for line in r.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "assistant":
            tools += [{"tool": b["name"], "input": b["input"]} for b in ev["message"].get("content", []) if b.get("type") == "tool_use"]
        elif ev.get("type") == "result":
            final = ev
    if final is None or final.get("is_error"):
        msg = str(final.get("result") if final else r.stderr)[:300]
        raise (rp.UsageLimit if "limit" in msg.lower() else RuntimeError)(msg)
    text = final["result"].strip()
    parsed = json.loads(text[text.find("["): text.rfind("]") + 1])
    rec = {"parsed": parsed, "tool_calls": tools, "cost_usd": final.get("total_cost_usd"), "num_turns": final.get("num_turns"),
           "duration_ms": final.get("duration_ms"), "models": list(final.get("modelUsage", {})), "usage": final.get("usage")}
    json.dump(rec, open(path, "w"), indent=1)
    return rec


def run_target(t, data_dir, run_dir):
    d = os.path.join(run_dir, t["symbol"])
    lib = os.path.abspath(os.path.join(run_dir, "_library", t["symbol"]))
    press = open(os.path.join(data_dir, "press", t["symbol"] + ".txt")).read()
    target = build_library(t, os.path.join(data_dir, "calls.jsonl"), press, lib)
    user = (f"Company: {t['company']} ({t['symbol']})\nCall: {rp.label(target)}\n"
            f"=== TODAY'S PREPARED REMARKS ===\n{target['prepared']}\n")
    rec = run_agent(SYS_AGENT, user, lib, os.path.join(d, "gen_AG.json"))
    outside = [c for c in rec["tool_calls"] if any(isinstance(v, str) and (v.startswith("/") and not v.startswith(lib) or ".." in v)
                                                    for v in c["input"].values())]
    preds = rp.as_list(rec["parsed"])
    res = json.load(open(os.path.join(d, "result.json")))
    actual_txt = "".join(f"[{i + 1}] {a['first_question']}\n\n" for i, a in enumerate(res["actual"]))
    judge_user = (f"Company: {t['company']}\n\nACTUAL QUESTIONS\n{actual_txt}\nPREDICTED QUESTIONS\n"
                  + "".join(f"({q['rank']}) {q['question']}\n" for q in preds))
    res["predictions"]["AG"] = preds
    res["judged"]["AG"] = rp.call_model(rp.SYS_JUDGE, judge_user, os.path.join(d, "judge_AG.json"))
    json.dump(res, open(os.path.join(d, "result.json"), "w"), indent=1)
    return t["symbol"], len(rec["tool_calls"]), len(outside), rec["cost_usd"]


def main(data_dir, run_dir, symbols, workers="3"):
    rp.EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    targets = [t for t in json.load(open(os.path.join(data_dir, "targets.json")))["targets"] if t["symbol"] in symbols.split(",")]
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run_target, t, data_dir, run_dir): t["symbol"] for t in targets}
        for f in cf.as_completed(futs):
            try:
                s, n, out, cost = f.result()
                print(f"done {s}: {n} tool calls, {out} outside the library, cost ${cost:.2f}", flush=True)
            except rp.UsageLimit as e:
                print("USAGE LIMIT", futs[f], e, flush=True)
                for g in futs:
                    g.cancel()
            except Exception as e:
                print("FAILED", futs[f], repr(e)[:300], flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
