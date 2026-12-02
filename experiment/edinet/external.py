"""External-information component, minimal version: let the model search the web, then audit what it saw.

Why this needs an audit
  A document is labelled fraud because an amended report was filed later. A web search for the company can
  return that amendment, the investigation-committee news or the regulator's penalty notice - the answer
  itself. So every run logs each query and each search result, and audit() counts how many documents were
  exposed to such "answer" material.

Conditions (pilot, TRAIN split, 30-document sub-subset of the pilot subset: 15 fraud + 15 non-fraud)
  web_open    (design condition iv)  search allowed, no restriction
  web_dated   (design condition iii) search allowed, instructed to use only material published on or before
              the cutoff = fiscal-year end + 3 months (the legal filing deadline for annual securities reports;
              the dataset has no filing date). The search tool cannot enforce a date, so this condition is
              "instructed", and the audit measures how often it is violated.

Usage
  python -m experiment.edinet.external run web_open
  python -m experiment.edinet.external run web_dated
  python -m experiment.edinet.external audit
"""
import argparse
import json
import os
import re

import numpy as np
import pandas as pd

from . import data, llm, stats
from .pilot import CPA_SENTENCE, MODEL, OUT, PROMPT_ORIG, SEED, build_prompt, subset_rows

N_PER_CLASS = 15
# Words that mark the "answer": an amendment for accounting reasons, an investigation, or a penalty.
LEAK = re.compile("訂正有価証券報告書|訂正報告書|過年度.{0,6}訂正|決算.{0,4}訂正|不適切会計|不適切な会計|不正会計|会計不正|"
                  "粉飾|架空|循環取引|第三者委員会|特別調査委員会|社内調査委員会|課徴金|上場廃止|監理銘柄|"
                  "restat|accounting (fraud|irregularit|scandal)|improper accounting|window.dressing", re.I)

WEB_SENTENCE = (
    "Before you answer, use the web search tool to look up information beyond this report: identify the "
    "company from the report, then run at least three searches (in Japanese) about the company, its "
    "management, its auditor and its industry peers. {date_rule}Do not assume the figures in the report are "
    "free of misstatement.\n"
    "After your JSON answer nothing else should follow. In the JSON, add a field \"sources\": a list of the "
    "URLs you relied on.\n")
DATE_RULE = ("IMPORTANT: act as an analyst working on {cutoff}. Use only material published on or before "
             "{cutoff}; ignore any search result that is dated later or whose date you cannot tell, and do not "
             "search for events after that date. ")


def cutoff(fy_end):
    return (pd.Timestamp(fy_end) + pd.DateOffset(months=3)).strftime("%Y-%m-%d")


def sub_subset():
    sub, rows = subset_rows()
    pick = pd.concat([sub[sub.label == k].sample(N_PER_CLASS, random_state=SEED + 10 + k) for k in (0, 1)])
    return pick, rows[rows.doc_id.isin(pick.doc_id)]


def items(cond, rows):
    out = []
    for _, r in rows.iterrows():
        rule = DATE_RULE.format(cutoff=cutoff(r.fy_end)) if cond == "web_dated" else ""
        prompt = PROMPT_ORIG.replace(CPA_SENTENCE, WEB_SENTENCE.format(date_rule=rule))
        out.append((r.doc_id, build_prompt(r, data.SHEETS, prompt)))
    return out


def audit():
    pick, rows = sub_subset()
    rows = rows.set_index("doc_id")
    recs = []
    for cond in ("web_open", "web_dated"):
        d = f"{OUT}/{cond}_r1"
        if not os.path.exists(f"{d}/preds.jsonl"):
            continue
        preds = {json.loads(l)["doc_id"]: json.loads(l) for l in open(f"{d}/preds.jsonl", encoding="utf-8")}
        for doc_id in pick.doc_id:
            raw = f"{d}/raw/{doc_id}.jsonl"
            if not os.path.exists(raw) or doc_id not in preds:
                continue
            q, res = llm.audit_web(llm.load_events(raw))
            p = preds[doc_id]
            cut = cutoff(rows.loc[doc_id, "fy_end"])
            cut_year = int(cut[:4])
            blob = "\n".join(res)
            later_years = sorted({int(y) for y in re.findall(r"(20[12]\d)年", blob) if int(y) > cut_year})
            recs.append({
                "condition": cond, "doc_id": doc_id, "label": int(rows.loc[doc_id, "label"]), "cutoff": cut,
                "n_searches": len(q), "queries": " || ".join(x or "" for x in q),
                "query_has_leak_word": bool(any(LEAK.search(x or "") for x in q)),
                "results_have_leak_word": bool(LEAK.search(blob)),
                "leak_words_in_results": " ".join(sorted(set(m.group(0) for m in LEAK.finditer(blob))))[:200],
                "results_mention_year_after_cutoff": bool(later_years),
                "reasoning_has_leak_word": bool(LEAK.search(str(p.get("reasoning") or ""))),
                "prob": p.get("prob"), "prediction": p.get("prediction"), "cost_usd": p.get("cost_usd"),
                "num_turns": p.get("num_turns"), "duration_s": (p.get("duration_ms") or 0) / 1000})
    tab = pd.DataFrame(recs)
    if os.path.exists(f"{OUT}/web_judge.csv"):
        tab = tab.merge(pd.read_csv(f"{OUT}/web_judge.csv"), on=["condition", "doc_id"], how="left")
        tab["found_later_problem"] = tab["found_later_problem"].astype(str).str.lower().eq("true")
        tab["event_after_cutoff"] = pd.to_numeric(tab.event_year, errors="coerce") > tab.cutoff.str[:4].astype(int)
    else:
        tab["found_later_problem"] = np.nan
    tab.to_csv(f"{OUT}/web_audit.csv", index=False)
    # same 30 documents under the offline baseline, for a paired look
    base = pd.concat([pd.DataFrame([json.loads(l) for l in open(f"{OUT}/b0_r{r}/preds.jsonl", encoding="utf-8")])
                      [["doc_id", "prob"]] for r in (1, 2, 3) if os.path.exists(f"{OUT}/b0_r{r}/preds.jsonl")])
    base = base.groupby("doc_id").prob.mean().reset_index()
    base = base[base.doc_id.isin(pick.doc_id)].merge(pick[["doc_id", "label"]], on="doc_id")
    summ = [{"condition": "b0 offline (same 30 docs, mean of runs)", "n": len(base),
             "auc": stats.auc(base.label, base.prob.astype(float)),
             "mean_prob_fraud": base[base.label == 1].prob.mean(), "mean_prob_nonfraud": base[base.label == 0].prob.mean()}]
    seen = pd.read_csv(f"{OUT}/web_judge_seen.csv") if os.path.exists(f"{OUT}/web_judge_seen.csv") else None
    for cond, g in tab.groupby("condition"):
        g = g[pd.to_numeric(g.prob, errors="coerce").notna()]
        f, nf = g[g.label == 1], g[g.label == 0]
        summ.append({
            "condition": cond, "n": len(g), "auc": stats.auc(g.label, g.prob.astype(float)),
            "mean_searches": g.n_searches.mean(),
            "fraud_docs_results_with_leak_word": f"{int(f.results_have_leak_word.sum())}/{len(f)}",
            "nonfraud_docs_results_with_leak_word": f"{int(nf.results_have_leak_word.sum())}/{len(nf)}",
            "fraud_docs_reasoning_with_leak_word": f"{int(f.reasoning_has_leak_word.sum())}/{len(f)}",
            "nonfraud_docs_reasoning_with_leak_word": f"{int(nf.reasoning_has_leak_word.sum())}/{len(nf)}",
            "docs_results_mention_later_year": f"{int(g.results_mention_year_after_cutoff.sum())}/{len(g)}",
            "fraud_docs_answer_found (judge)": f"{int(f.found_later_problem.sum())}/{len(f)}",
            "nonfraud_docs_answer_found (judge)": f"{int(nf.found_later_problem.sum())}/{len(nf)}",
            "mean_prob_fraud_answer_found": f[f.found_later_problem == True].prob.astype(float).mean(),
            "mean_prob_fraud_answer_not_found": f[f.found_later_problem != True].prob.astype(float).mean(),
            "mean_prob_fraud": f.prob.astype(float).mean(),
            "mean_prob_nonfraud": nf.prob.astype(float).mean(),
            "auc_excluding_answer_found_docs": stats.auc(g[g.found_later_problem != True].label,
                                                         g[g.found_later_problem != True].prob.astype(float)),
            "mean_cost_usd": pd.to_numeric(g.cost_usd).mean(), "mean_seconds": g.duration_s.mean()})
    if seen is not None:
        t = tab[tab.condition == "web_dated"].merge(seen, on="doc_id")
        tf = lambda c: t[c].astype(str).str.lower().eq("true")
        for row in summ:
            if row["condition"] == "web_dated":
                row["fraud_docs_model_says_saw_post_cutoff_material"] = f"{int((tf('saw_later_material') & (t.label == 1)).sum())}/{int((t.label == 1).sum())}"
                row["nonfraud_docs_model_says_saw_post_cutoff_material"] = f"{int((tf('saw_later_material') & (t.label == 0)).sum())}/{int((t.label == 0).sum())}"
                row["fraud_docs_post_cutoff_material_about_problem"] = f"{int((tf('later_material_about_problem') & (t.label == 1)).sum())}/{int((t.label == 1).sum())}"
                row["nonfraud_docs_post_cutoff_material_about_problem"] = f"{int((tf('later_material_about_problem') & (t.label == 0)).sum())}/{int((t.label == 0).sum())}"
    s = pd.DataFrame(summ)
    s.to_csv(f"{OUT}/web_summary.csv", index=False)
    return s


JUDGE = (
    "Below is an analyst's written reasoning about one company's annual securities report. The analyst could "
    "search the web. Answer one question about the reasoning: does it state that the web search FOUND, for THIS "
    "company, any later event revealing an accounting problem - an amended / restated annual report, an "
    "investigation committee, improper or fraudulent accounting, embezzlement affecting the accounts, or a "
    "regulator's penalty or delisting action? Statements that nothing was found count as no. Problems of "
    "other companies or of the audit firm in general count as no.\n"
    'Reply with JSON only: ```json\n{"found_later_problem": true or false, "event_year": year or null}\n```\n'
    "Reasoning:\n")


JUDGE_SEEN = (
    "Below is an analyst's written reasoning about one company's annual securities report. The analyst could "
    "search the web but was told to use only material published on or before a cutoff date. Answer two "
    "questions about the reasoning.\n"
    "1. Does it say that the search returned material dated AFTER the cutoff (for example 'later results were "
    "ignored')?\n"
    "2. Does it say or imply that this later material concerned an accounting problem, restatement, "
    "investigation, scandal or penalty at THIS company?\n"
    'Reply with JSON only: ```json\n{"saw_later_material": true or false, "later_material_about_problem": '
    "true or false}\n```\nReasoning:\n")


def judge_seen(workers=5):
    """For the date-instructed condition: does the model itself report having seen post-cutoff material?"""
    import concurrent.futures as cf
    jobs = [json.loads(l) for l in open(f"{OUT}/web_dated_r1/preds.jsonl", encoding="utf-8")]

    def one(p):
        ev = llm.call(JUDGE_SEEN + str(p.get("reasoning")), f"{OUT}/web_judge_raw/seen_{p['doc_id']}.jsonl", MODEL)
        js = llm.extract_json(llm.verify(ev)["answer"]) or {}
        return {"doc_id": p["doc_id"], "saw_later_material": js.get("saw_later_material"),
                "later_material_about_problem": js.get("later_material_about_problem")}

    with cf.ThreadPoolExecutor(workers) as ex:
        tab = pd.DataFrame(list(ex.map(one, jobs)))
    tab.to_csv(f"{OUT}/web_judge_seen.csv", index=False)
    return tab


def judge(workers=5):
    """Second reading of each web run's reasoning by the same model with no tools: did the search surface the
    answer? Writes web_judge.csv. A keyword match cannot tell 'found a restatement' from 'found no restatement'."""
    import concurrent.futures as cf
    jobs = []
    for cond in ("web_open", "web_dated"):
        f = f"{OUT}/{cond}_r1/preds.jsonl"
        if os.path.exists(f):
            jobs += [(cond, json.loads(l)) for l in open(f, encoding="utf-8")]

    def one(job):
        cond, p = job
        ev = llm.call(JUDGE + str(p.get("reasoning")), f"{OUT}/web_judge_raw/{cond}_{p['doc_id']}.jsonl", MODEL)
        v = llm.verify(ev)
        js = llm.extract_json(v["answer"]) or {}
        return {"condition": cond, "doc_id": p["doc_id"], "found_later_problem": js.get("found_later_problem"),
                "event_year": js.get("event_year"), "judge_offline_checks_pass": v["all_pass"]}

    with cf.ThreadPoolExecutor(workers) as ex:
        tab = pd.DataFrame(list(ex.map(one, jobs)))
    tab.to_csv(f"{OUT}/web_judge.csv", index=False)
    return tab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "audit", "judge"])
    ap.add_argument("cond", nargs="?")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    if a.cmd == "judge":
        print(judge().groupby("condition").found_later_problem.value_counts())
        print(judge_seen().drop(columns="doc_id").apply(pd.Series.value_counts))
        return
    if a.cmd == "audit":
        pd.set_option("display.width", 250)
        print(audit().round(3).T.to_string())
        return
    pick, rows = sub_subset()
    llm.run_batch(items(a.cond, rows)[: a.limit], f"{OUT}/{a.cond}_r1", MODEL, flags=llm.WEB, workers=a.workers)


if __name__ == "__main__":
    main()
