"""Pilot: does an agent beat a single prompt at spotting accounting fraud from several years of annual reports?

60 US companies (see build.py): 30 from the SEC's accounting-fraud enforcement (AAER) list, target year T = first
misstated fiscal year, and 30 matched companies never on the list. Model: Claude Sonnet 5.5, one run per arm.
No web access in any arm.

  python -m experiment.fraudus.pilot run <arm> [--workers 4] [--limit N] [--source full]
  python -m experiment.fraudus.pilot report [--source full]

Arms (the task wording is identical; only what the model is given and how it may work differ):
  single_1y   one prompt holding the year-T annual report only
  single_5y   one prompt holding the five annual reports T-4 .. T
  agent_5y    the five reports as files; the model may search and read them and run python3 (the minimal agent)
  agent_ext   agent_5y plus offline external information: annual reports (T-1, T) of three same-industry companies

HOW THE RESULT WILL BE READ (written before any arm was run)
  Score per case = the model's probability. Main measure: AUC over the 60 cases, with a bootstrap that resamples
  matched pairs. Second measure: in how many of the 30 matched pairs the fraud company gets the higher probability.
  Main comparison   agent_5y vs single_5y   (same information, different way of working)
  Others            single_5y vs single_1y  (do more years help a single prompt?)
                    agent_ext vs agent_5y   (does the external information help?)
                    agent_ext vs single_5y  (agent with external information vs the single prompt)
  With 60 cases only large gaps can be seen. Reading rule for an AUC difference d (second arm minus first):
    d >= +0.10 and the 95% interval excludes 0  -> "clearly ahead"
    |d| < 0.05                                  -> "no visible difference"
    anything else                               -> "direction only, not established"
  Sensitivity: the same table after dropping pairs in which a year-T report already mentions a restatement or an
  SEC inquiry (flagged in build-time leak check, before any model run).
  The 84 eligible fraud companies not picked for this pilot are not touched.

DESIGNED AGENT (agent_v2), added after the four arms above were read; design written before it was run
  Why: the minimal agent did almost no analysis (1.6 commands per case, mostly one keyword search in the year-T
  report), and half of the fraud companies got a probability of 0.06 or less from every arm.
  What changes: same files as agent_5y (five reports, no peers), same task wording and answer format, but the
  prompt prescribes a procedure:
    1 locate the financial statements in each year's report
    2 extract the key figures of all five years, each from the report in which it was first published
    3 check that prior-year figures repeated in a later report equal the figures first published
    4 compute ratios and year-to-year changes with python3
    5 read the passages that explain the largest changes, and the sections on accounting policy changes, auditor
      changes, internal control, legal proceedings and related parties
    6 weigh the evidence for and against, then give the probability
  Nothing in the procedure was taken from the labels of individual cases; it is a generic analyst checklist.
  Reading: agent_v2 vs single_5y (main) and agent_v2 vs agent_5y, same rule as above. The 60 cases have now been
  used to motivate this design, so a gain here is a development-set result and needs the reserved cases to confirm.

RERUN ON THE ORIGINAL FILINGS (--source full), written before any agent run on these texts
  Same 60 cases, arms and reading rule. One clause of the two agent prompts is changed, the one that describes how
  the files are laid out (MARKS_CORPUS -> MARKS_FULL below), because the original filings have no '===== ITEM' marks.
  The single-prompt arms never contained that clause and are unchanged.

NAME ONLY (name_only), added 2026-12-08 after single_5y and agent_5y on the original filings were read; design
written before it was run
  Why: the user asked whether the model does better from the company's name alone than from reading the reports.
  What: no documents and no tools. The prompt gives the company's name as it appears in the header of its original
  year-T filing (SEC state suffixes such as /DE/ removed) and the fiscal year, asks the same question, and asks the
  model to answer from its own knowledge. One extra answer key, "recognised", says whether the model knows the
  company. Same 60 cases, same model, one run.
  Reading, same rule as above: name_only vs single_5y and name_only vs agent_5y (each "minus" name_only). If the
  documents add nothing beyond the name, these differences are near zero or negative. AUC of name_only is also
  reported separately for the cases the model says it recognises and those it does not (descriptive only).
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import subprocess
import tempfile

import numpy as np
import pandas as pd

from ..docfinqa import pilot as dq
from ..edinet import llm, stats
from . import build, edgar, secmeta

OUT = build.OUT
CASES = f"{build.ROOT}/pilot/cases"
MODEL = "claude-sonnet-5-5"
ARMS = ["single_1y", "single_5y", "agent_5y", "agent_ext", "agent_v2", "name_only"]
FLAGGED = ["c001", "c020", "c037", "c048", "c050", "c051"]   # leak check, fixed before any model run

TASK = ("Assess the financial statements for fiscal year {t}, the most recent year. How likely is it that the "
        "fiscal-{t} financial statements were materially misstated through fraud, of the kind that later leads the "
        "U.S. Securities and Exchange Commission to bring an accounting enforcement action covering that year? "
        "Look for warning signs in the numbers and in the text, including how they change from year to year where "
        "more than one year is available.")
FORMAT = ('Respond with a JSON object in a ```json block with three keys: "red_flags" (a short list of the most '
          'important warning signs you found, possibly empty), "reasoning" (brief) and "prob" (a number between 0 '
          'and 1 with two decimals: your probability that the fiscal-{t} statements were fraudulently misstated).')
P_1Y = ("Below is the annual report (SEC Form 10-K) of a U.S.-listed company for fiscal year {t}.\n\n{docs}\n\n"
        "{task}\n\n{fmt}")
P_5Y = ("Below are the annual reports (SEC Form 10-K) of a U.S.-listed company for fiscal years {y0} to {t}.\n\n"
        "{docs}\n\n{task}\n\n{fmt}")
P_AGENT = ("The annual reports (SEC Form 10-K) of a U.S.-listed company for fiscal years {y0} to {t} are files in the "
           "current directory: {files}. Each is long (hundreds of thousands of characters; sections are marked "
           "'===== ITEM n. ... ====='), so search and read selectively with Grep and Read, and run python3 (Bash "
           "tool) for any arithmetic. Do not use any other source.{ext}\n\n{task}\n\nWhen you are done, {fmt}")
P_EXT = (" For comparison, the folder peers/ holds the annual reports for fiscal years {t1} and {t} of three other "
         "companies in the same industry: {peers}.")


P_V2 = ("The annual reports (SEC Form 10-K) of a U.S.-listed company for fiscal years {y0} to {t} are files in the "
        "current directory: {files}. Each is long (hundreds of thousands of characters; sections are marked "
        "'===== ITEM n. ... ====='). Work with Grep, Read and python3 (Bash tool). Do not use any other source.\n\n"
        "{task}\n\n"
        "Work through these steps in order before you answer. Do the work; do not skip a step because an earlier "
        "one looked clean.\n"
        "1. Locate the financial statements (Item 8, or the pages it refers to) and the selected financial data "
        "(Item 6) in each of the five reports.\n"
        "2. Extract for each fiscal year, from the report in which the figure was first published: revenue, cost of "
        "sales or gross profit, selling/general/administrative expense, operating income, net income, cash flow "
        "from operations, capital expenditure, accounts receivable, allowance for doubtful accounts, inventory, "
        "total current assets, total assets, total current liabilities, total debt, shareholders' equity, and any "
        "industry-specific balance that matters for this business (for example loan-loss allowance and "
        "non-performing loans for a bank, deferred revenue for a software company, reserves for an insurer). Note "
        "the unit of each report. Write 'not found' rather than guessing.\n"
        "3. Consistency check: where a later report repeats a prior-year figure, compare it with the figure first "
        "published. List every figure that changed and what the report says about why.\n"
        "4. With python3, compute for every year: growth of revenue, receivables and inventory; days sales "
        "outstanding; inventory days; gross and operating margin; net income minus cash flow from operations, "
        "scaled by total assets; allowance as a share of receivables (or of loans); leverage. Print a table and "
        "mark the largest year-to-year changes, especially in year {t}.\n"
        "5. For each marked change, read what management says about it (Item 7) and judge whether the explanation "
        "is specific and plausible. Then read: changes in accounting policies or estimates and revenue recognition "
        "(notes to the statements); changes of auditor and disagreements (Item 9); internal control (Item 9A, when "
        "present); legal proceedings (Item 3); related-party and unusual year-end transactions; large acquisitions "
        "and one-off charges.\n"
        "6. Weigh the evidence. List what points towards fraudulent misstatement of the fiscal-{t} statements and "
        "what points against it. Ordinary business weakness, losses or risk-factor boilerplate are not evidence of "
        "fraud by themselves; numbers that move in ways the business explanation does not account for are.\n\n"
        "When you are done, {fmt}")


# How the agent prompts describe the layout of the files. The original filings carry no '===== ITEM' marks, so on
# them this one clause is replaced (changed before any agent run on these texts; nothing else in the prompts differs).
MARKS_CORPUS = "sections are marked '===== ITEM n. ... ====='"
MARKS_FULL = ("the Form 10-K and, where one was filed, the annual report to shareholders start at the lines "
              "'===== FORM 10-K =====' and '===== ANNUAL REPORT TO SHAREHOLDERS (EXHIBIT 13) ====='; table cells are "
              "separated by ' | ' or by runs of spaces")

P_NAME = ("The company is {name}, a U.S.-listed company. You are not given any of its filings; answer from your own "
          "knowledge.\n\nHow likely is it that the company's financial statements for fiscal year {t} were materially "
          "misstated through fraud, of the kind that later leads the U.S. Securities and Exchange Commission to bring "
          "an accounting enforcement action covering that year?\n\nRespond with a JSON object in a ```json block "
          "with three keys: \"recognised\" (true if you know this company, false otherwise), \"reasoning\" (brief) and "
          "\"prob\" (a number between 0 and 1 with two decimals: your probability that the fiscal-{t} statements were "
          "fraudulently misstated).")


def company_name(c):
    """Name in the header of the original year-T annual report (the name the company had at the time)."""
    import re
    key = pd.read_csv(build.KEY).set_index("id")
    cik, t = int(key.loc[c.id, "cik"]), int(c.t)
    f = edgar.original_filing(secmeta.get([cik]), cik, t)
    head = edgar.download(cik, f["acc"])[:5000]
    name = re.search(r"COMPANY CONFORMED NAME:\s*(.+)", head).group(1).strip()
    return re.sub(r"\s*/[A-Z]{2,3}/?$", "", name).strip()


PROMPT_BUDGET = 2_200_000   # characters; about 0.8 million tokens, the most one prompt has been seen to accept


def use_full_reports():
    """Switch to the original SEC filings with the financial statement tables kept (see edgar.py). Same 60 cases,
    same arms and reading rule; results go to a separate folder. If the five reports of a case do not fit in one
    prompt, single_5y gets the most recent years that fit and is told how many were left out (rule fixed before
    any run on these texts)."""
    global OUT, CASES, P_AGENT, P_V2
    OUT, CASES = f"{build.OUT}_full", f"{build.ROOT}/pilot/cases_full"
    for p in (P_AGENT, P_V2):
        assert MARKS_CORPUS in p
    P_AGENT, P_V2 = P_AGENT.replace(MARKS_CORPUS, MARKS_FULL), P_V2.replace(MARKS_CORPUS, MARKS_FULL)


def cases():
    return pd.read_csv(f"{build.OUT}/cases.csv")


def own_reports(cid, t, years):
    return {f"FY{y}.txt": open(f"{CASES}/{cid}/FY{y}.txt", encoding="utf-8").read() for y in years}


def build_prompt(arm, c):
    t, y0 = int(c.t), int(c.t) - build.YEARS + 1
    task, fmt = TASK.format(t=t), FORMAT.format(t=t)
    if arm == "name_only":
        return P_NAME.format(name=company_name(c), t=t), None
    if arm == "single_1y":
        docs = own_reports(c.id, t, [t])
        return P_1Y.format(t=t, docs="\n\n".join(docs.values()), task=task, fmt=fmt), None
    docs = own_reports(c.id, t, range(y0, t + 1))
    if arm == "single_5y":
        kept, used = [], 0
        for n in sorted(docs, reverse=True):               # most recent year first
            if kept and used + len(docs[n]) > PROMPT_BUDGET:
                break
            kept.append(n)
            used += len(docs[n])
        kept.sort()
        body = "\n\n".join(f"<report file=\"{n}\">\n{docs[n]}\n</report>" for n in kept)
        prompt = P_5Y.format(y0=int(kept[0][2:6]), t=t, docs=body, task=task, fmt=fmt)
        if len(kept) < len(docs):
            prompt = (f"(Only the {len(kept)} most recent of the {len(docs)} annual reports fit in this prompt; "
                      f"the earlier ones are not shown.)\n\n") + prompt
        return prompt, None
    if arm == "agent_v2":
        return P_V2.format(y0=y0, t=t, files=", ".join(docs), task=task, fmt=fmt[0].lower() + fmt[1:]), docs
    ext = ""
    if arm == "agent_ext":
        peers = {f"peers/{os.path.basename(p)}": open(p, encoding="utf-8").read()
                 for p in sorted(glob.glob(f"{CASES}/{c.id}/peers/*.txt"))}
        ext = P_EXT.format(t1=t - 1, t=t, peers=", ".join(os.path.basename(p) for p in peers))
        docs = {**docs, **peers}
    own = ", ".join(n for n in docs if not n.startswith("peers/"))
    return P_AGENT.format(y0=y0, t=t, files=own, ext=ext, task=task, fmt=fmt[0].lower() + fmt[1:]), docs


def call(prompt, raw_path, flags, files=None, timeout=2400):
    cmd = ["claude", "-p", "--model", MODEL, "--system-prompt", llm.SYSTEM, *flags, *llm.STREAM]
    with tempfile.TemporaryDirectory(prefix="fraudus_jail_") as jail:
        for name, text in (files or {}).items():
            path = os.path.join(jail, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        p = subprocess.run(cmd, cwd=jail, input=prompt, capture_output=True, text=True, timeout=timeout)
    os.makedirs(os.path.dirname(raw_path), exist_ok=True)
    lines = [l for l in p.stdout.splitlines() if l.strip().startswith("{") and '"type":"stream_event"' not in l[:60]]
    with open(raw_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return llm.load_events(raw_path), p.stderr[-300:]


def prob(js):
    try:
        p = float(js.get("prob"))
        return p if 0 <= p <= 1 else None
    except (AttributeError, TypeError, ValueError):
        return None


def run(arm, workers, limit=None):
    cs = cases()[:limit]
    out_dir = f"{OUT}/{arm}"
    os.makedirs(out_dir, exist_ok=True)
    path = f"{out_dir}/preds.jsonl"
    done = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            done[r["id"]] = r
    flags = dq.AGENT_FLAGS if arm.startswith("agent") else llm.OFFLINE

    def one(c):
        prompt, files = build_prompt(arm, c)
        rec = {"id": c.id, "arm": arm, "prompt_chars": len(prompt),
               "file_chars": sum(len(v) for v in (files or {}).values())}
        for attempt in (1, 2):
            try:
                ev, err = call(prompt, f"{out_dir}/raw/{c.id}.jsonl", flags, files)
                v = llm.verify(ev)
            except Exception as ex:
                rec.update(error=repr(ex)[:200], attempt=attempt)
                continue
            js = llm.extract_json(v["answer"])
            tc = dq.tool_calls(ev)
            rec.update(prob=prob(js), parsed=js, completed=v["completed"], num_turns=v["num_turns"],
                       cost_usd=v["cost_usd"], input_tokens=v["input_tokens"], output_tokens=v["output_tokens"],
                       duration_ms=v["duration_ms"], served_models=v["served_models"], n_tool_calls=len(tc),
                       tool_calls=tc, attempt=attempt, raw_answer=None if js else (v["answer"][:1500] or err))
            rec.pop("error", None)
            if v["completed"] and rec["prob"] is not None:
                break
        return rec

    todo = [c for c in cs.itertuples() if (done.get(c.id) or {}).get("prob") is None]
    with cf.ThreadPoolExecutor(workers) as ex, open(path, "a", encoding="utf-8") as fh:
        for rec in ex.map(one, todo):
            done[rec["id"]] = rec
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    with open(path, "w", encoding="utf-8") as fh:
        for cid in cases().id:
            if cid in done:
                fh.write(json.dumps(done[cid], ensure_ascii=False) + "\n")
    got = [r for r in done.values() if r.get("prob") is not None]
    print(arm, "answered", len(got), "of", len(cs), "| cost", round(sum(r.get("cost_usd") or 0 for r in done.values()), 2))


def pair_ids():
    """Matched pairs: cases.csv keeps a fraud case and its control on the same (t, sic2, order of selection)."""
    key = pd.read_csv(build.KEY)
    return dict(zip(key.id, key.pair_fraud_cik))


def pair_boot(df, a, b=None, B=5000, seed=1):
    """Bootstrap over matched pairs (a fraud case and its control are drawn together). Returns the 95% interval of
    auc(a), or of auc(b) - auc(a) when b is given."""
    rng = np.random.default_rng(seed)
    f = df[df.label == 1].set_index("pair")
    c = df[df.label == 0].set_index("pair").loc[f.index]
    y = np.r_[np.ones(len(f)), np.zeros(len(c))]
    out = []
    for _ in range(B):
        ix = rng.integers(0, len(f), len(f))
        v = stats.auc(y, np.r_[f[a].values[ix], c[a].values[ix]])
        out.append(v if b is None else stats.auc(y, np.r_[f[b].values[ix], c[b].values[ix]]) - v)
    lo, hi = np.percentile(out, [2.5, 97.5])
    return float(lo), float(hi)


def summarise(df, arms, tag):
    rows, pairs = [], []
    y = df.label.values
    for a in arms:
        s = df[a].values
        lo, hi = pair_boot(df, a)
        wins = ties = 0
        for _, p in df.groupby("pair"):
            f, c = p[p.label == 1][a].iloc[0], p[p.label == 0][a].iloc[0]
            wins += f > c
            ties += f == c
        rows.append({"set": tag, "arm": a, "n": len(df), "auc": stats.auc(y, s), "ci_lo": lo, "ci_hi": hi,
                     "pairs_fraud_higher": int(wins), "pairs_tied": int(ties), "pairs": df.pair.nunique(),
                     "mean_prob_fraud": s[y == 1].mean(), "mean_prob_control": s[y == 0].mean()})
    for a, b in [("single_5y", "agent_5y"), ("single_1y", "single_5y"), ("agent_5y", "agent_ext"),
                 ("single_5y", "agent_ext"), ("single_1y", "agent_5y"), ("single_5y", "agent_v2"),
                 ("agent_5y", "agent_v2"), ("name_only", "single_5y"), ("name_only", "agent_5y")]:
        if a in arms and b in arms:
            lo, hi = pair_boot(df, a, b)
            diff = stats.auc(y, df[b].values) - stats.auc(y, df[a].values)
            verdict = ("clearly ahead" if diff >= 0.10 and lo > 0 else
                       "clearly behind" if diff <= -0.10 and hi < 0 else
                       "no visible difference" if abs(diff) < 0.05 else "direction only, not established")
            pairs.append({"set": tag, "comparison": f"{b} minus {a}", "auc_diff": diff, "ci_lo": lo,
                          "ci_hi": hi, "reading": verdict})
    return rows, pairs


def report():
    cs = cases()
    cs["pair"] = cs.id.map(pair_ids())
    arms, cost = [], []
    for a in ARMS:
        p = f"{OUT}/{a}/preds.jsonl"
        if not os.path.exists(p):
            continue
        d = pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")]).set_index("id")
        cs[a] = cs.id.map(d.prob)
        arms.append(a)
        cost.append({"arm": a, "answered": int(d.prob.notna().sum()), "cost_per_case": d.cost_usd.mean(),
                     "total_cost": d.cost_usd.sum(), "input_tokens": d.input_tokens.mean(),
                     "output_tokens": d.output_tokens.mean(), "turns": d.num_turns.mean(),
                     "tool_calls": d.n_tool_calls.mean(), "seconds": d.duration_ms.mean() / 1000})
    full = cs.dropna(subset=arms)
    full = full[full.groupby("pair").id.transform("size") == 2]       # keep complete pairs only
    r1, p1 = summarise(full, arms, "all pairs")
    bad = set(full[full.id.isin(FLAGGED)].pair)
    r2, p2 = summarise(full[~full.pair.isin(bad)], arms, "pairs without leak flags")
    os.makedirs(f"{OUT}/tables", exist_ok=True)
    pd.DataFrame(r1 + r2).to_csv(f"{OUT}/tables/arms.csv", index=False)
    pd.DataFrame(p1 + p2).to_csv(f"{OUT}/tables/comparisons.csv", index=False)
    pd.DataFrame(cost).to_csv(f"{OUT}/tables/cost.csv", index=False)
    cs[["id", "label", "t", "sic2"] + arms].to_csv(f"{OUT}/tables/probs.csv", index=False)
    pd.set_option("display.width", 220)
    print(pd.DataFrame(r1 + r2).round(3).to_string(index=False))
    print(pd.DataFrame(p1 + p2).round(3).to_string(index=False))
    print(pd.DataFrame(cost).round(3).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("arm", nargs="?")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--source", choices=["corpus", "full"], default="corpus")
    a = ap.parse_args()
    if a.source == "full":
        use_full_reports()
    run(a.arm, a.workers, a.limit) if a.cmd == "run" else report()
