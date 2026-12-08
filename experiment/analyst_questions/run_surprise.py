"""Add two conditions to an existing run_layers.py run.

L1S   prepared remarks + a three-line note on how the results compare with the analyst consensus (IBES)
L1R   prepared remarks only, generated a second time, to show how much a method varies between two runs
      (L1R3, L1R4, ... are further repeats of the same prompt)

Usage: python run_surprise.py <data_dir> <run_dir> <SYMBOL,SYMBOL,...> [workers] [conditions=L1S,L1R]
Needs <data_dir>/ibes/<SYMBOL>.txt from ibes_surprise.py. Results are added to <run_dir>/<SYMBOL>/result.json.
"""
import concurrent.futures as cf
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_layers as rl  # noqa: E402
import run_pilot as rp  # noqa: E402


def run_target(t, call, note, run_dir, conditions):
    d = os.path.join(run_dir, t["symbol"])
    res = json.load(open(os.path.join(d, "result.json")))
    head = f"Company: {t['company']} ({t['symbol']})\nCall: {rp.label(call)}\n"
    remarks = f"=== TODAY'S PREPARED REMARKS ===\n{call['prepared']}\n"
    consensus = f"=== RESULTS VERSUS ANALYST CONSENSUS (known before the call) ===\n{note}\n"
    prompts = {m: head + remarks + (consensus if m == "L1S" else "") for m in conditions}
    actual_txt = "".join(f"[{i + 1}] {a['first_question']}\n\n" for i, a in enumerate(res["actual"]))
    for m, user in prompts.items():
        p = rp.as_list(rp.call_model(rl.SYS_GEN, user, os.path.join(d, f"gen_{m}.json")))
        judge_user = (f"Company: {t['company']}\n\nACTUAL QUESTIONS\n{actual_txt}\nPREDICTED QUESTIONS\n"
                      + "".join(f"({q['rank']}) {q['question']}\n" for q in p))
        res["predictions"][m] = p
        res["judged"][m] = rp.call_model(rp.SYS_JUDGE, judge_user, os.path.join(d, f"judge_{m}.json"))
    json.dump(res, open(os.path.join(d, "result.json"), "w"), indent=1)
    return t["symbol"]


def main(data_dir, run_dir, symbols, workers="3", conditions="L1S,L1R"):
    rp.EMPTY_CWD = os.path.join(run_dir, "_cwd")
    os.makedirs(rp.EMPTY_CWD, exist_ok=True)
    targets = [t for t in json.load(open(os.path.join(data_dir, "targets.json")))["targets"]
               if t["symbol"] in symbols.split(",")]
    need = {(t["symbol"], t["year"], t["quarter"]) for t in targets}
    calls = {}
    for line in open(os.path.join(data_dir, "calls.jsonl")):
        c = json.loads(line)
        if (c["symbol"], c["year"], c["quarter"]) in need:
            calls[c["symbol"]] = c
    with cf.ThreadPoolExecutor(int(workers)) as ex:
        futs = {ex.submit(run_target, t, calls[t["symbol"]],
                          open(os.path.join(data_dir, "ibes", t["symbol"] + ".txt")).read(), run_dir,
                          conditions.split(",")): t["symbol"]
                for t in targets}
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
