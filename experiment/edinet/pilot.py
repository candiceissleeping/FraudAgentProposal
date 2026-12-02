"""Train-split pilot: baseline reproduction and one minimal version of each agent component.

Everything here uses the TRAIN split only. Subset: one document per company, 50 fraud + 50 non-fraud companies,
drawn with a fixed seed (results/edinet/pilot/subset.csv).

Conditions (all on the same documents, same model):
  b0         paper's prompt, Summary+BS+PL+CF+Text  (single-prompt baseline; run 3 times as r1..r3)
  b0_tables  paper's prompt, Summary+BS+PL+CF        (the paper's own ablation: no text)
  e1         paper's prompt, tables + a fixed short list of text sections   (extraction, list fixed in advance)
  e2         paper's prompt, tables + the sections a text probe ranked highest (extraction, list from train data)
  n1         prompt with the "do not check numbers" sentence replaced, all inputs + computed indicators (numeric)
  web_open / web_dated   WebSearch allowed, on a 30-document sub-subset     (external information)

Usage
  python -m experiment.edinet.pilot subset
  python -m experiment.edinet.pilot run b0 --rep 1 [--model claude-sonnet-5-5] [--workers 5]
  python -m experiment.edinet.pilot report
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

from . import data, llm, stats

OUT = "results/edinet/pilot"
SEED = 20261201
MODEL = "claude-sonnet-5-5"

# The fraud-detection prompt, copied from prompt/fraud_detection.yaml of github.com/SakanaAI/EDINET-Bench
# (Apache-2.0); identical to Figure 3 of the paper.
PROMPT_ORIG = (
    "Please analyze the following information extracted from a Japanese company's securities report for any signs "
    "of fraudulent activities.\n"
    'Please note that some data may be missing and represented as "-" due to parsing errors.\n'
    "The report has been verified by a certified public accountant, and the numerical values are consistent and "
    "correct from a calculation perspective. Therefore, please focus your analysis on non-numerical "
    "inconsistencies or logical red flags that could suggest fraud.\n"
    "Respond in the following format:\nJSON:\n```json\n{\n"
    '  "reasoning": "string",\n'
    '  "prob": float (between 0 and 1, probability that the report is fraudulent),\n'
    '  "prediction": int (0: No fraud, 1: fraud)\n}\n```\n'
    "The extracted securities report is as follows:")
CPA_SENTENCE = ("The report has been verified by a certified public accountant, and the numerical values are "
                "consistent and correct from a calculation perspective. Therefore, please focus your analysis on "
                "non-numerical inconsistencies or logical red flags that could suggest fraud.\n")
assert CPA_SENTENCE in PROMPT_ORIG


def build_prompt(row, sheets, prompt=PROMPT_ORIG):
    """Same concatenation as EDINET-Bench predict.py: prompt + "\\n".join(f"{sheet}: {example[sheet]}")."""
    return prompt + "\n".join(f"{s}: {row[s]}" for s in sheets)


def make_subset(n_per_class=50):
    df = data.load()
    rng = np.random.default_rng(SEED)
    one = df.groupby("edinet_code", sort=True).apply(lambda g: g.iloc[rng.integers(len(g))], include_groups=False)
    one = one.reset_index()
    pick = pd.concat([one[one.label == k].sample(n_per_class, random_state=SEED + k) for k in (0, 1)])
    pick = pick.sort_values("doc_id")[["doc_id", "edinet_code", "label", "fy"]]
    os.makedirs(OUT, exist_ok=True)
    pick.to_csv(f"{OUT}/subset.csv", index=False)
    return pick


def subset_rows():
    sub = pd.read_csv(f"{OUT}/subset.csv")
    df = data.load().set_index("doc_id")
    return sub, df.loc[sub.doc_id].reset_index()


def items_for(cond, rows):
    if cond == "b0":
        return [(r.doc_id, build_prompt(r, data.SHEETS)) for _, r in rows.iterrows()]
    if cond == "b0_tables":
        return [(r.doc_id, build_prompt(r, data.SHEETS[:4])) for _, r in rows.iterrows()]
    if cond == "e1":
        from . import sections
        return [(r.doc_id, sections.extracted_prompt(r)) for _, r in rows.iterrows()]
    if cond == "e2":
        from . import sections
        return [(r.doc_id, sections.extracted_prompt(r, sections.KEEP_PROBE)) for _, r in rows.iterrows()]
    if cond == "n1":
        from . import numeric
        return numeric.briefing_prompts(rows)
    raise SystemExit(f"unknown condition {cond}")


def load_preds(name):
    p = f"{OUT}/{name}/preds.jsonl"
    if not os.path.exists(p):
        return None
    return pd.DataFrame([json.loads(l) for l in open(p, encoding="utf-8")])


def summarize(name, sub):
    d = load_preds(name)
    if d is None or d.empty:
        return None
    d = sub.merge(d, on="doc_id", how="inner")
    ok = d["prob"].apply(lambda x: isinstance(x, (int, float)) and not pd.isna(x))
    dd = d[ok]
    y, s = dd.label.values, dd.prob.astype(float).values
    ci = stats.cluster_boot(y, s, groups=dd.edinet_code.values, B=2000, seed=1)
    pred = pd.to_numeric(dd.prediction, errors="coerce").fillna(0).astype(int).values
    return {"condition": name, "n": int(len(d)), "parsed": int(ok.sum()), "auc": stats.auc(y, s),
            "ci_lo": ci["lo"], "ci_hi": ci["hi"], "auc_within_year": stats.stratified_auc(y, s, dd.fy.values),
            "mcc": stats.mcc(y, pred), "pred_pos_rate": float(pred.mean()),
            "mean_prob_fraud": float(s[y == 1].mean()), "mean_prob_nonfraud": float(s[y == 0].mean()),
            "offline_checks_pass": int(dd.all_pass.sum()) if "all_pass" in dd else None,
            "cost_usd": float(pd.to_numeric(d.cost_usd, errors="coerce").sum()),
            "mean_input_tokens": float(pd.to_numeric(d.input_tokens, errors="coerce").mean()),
            "mean_seconds": float(pd.to_numeric(d.duration_ms, errors="coerce").mean() / 1000)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["subset", "run", "report"])
    ap.add_argument("cond", nargs="?")
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    if a.cmd == "subset":
        print(make_subset().groupby("label").size())
        return
    sub, rows = subset_rows()
    if a.cmd == "run":
        items = items_for(a.cond, rows)[: a.limit]
        name = f"{a.cond}_r{a.rep}"
        res = llm.run_batch(items, f"{OUT}/{name}", a.model, workers=a.workers)
        print(json.dumps(summarize(name, sub), indent=1))
        return
    names = sorted(n for n in os.listdir(OUT) if os.path.isdir(f"{OUT}/{n}"))
    tab = pd.DataFrame([s for s in (summarize(n, sub) for n in names) if s])
    tab.to_csv(f"{OUT}/summary.csv", index=False)
    print(tab.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
