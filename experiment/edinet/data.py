"""Download and load the EDINET-Bench fraud-detection split.

Source (taken from the paper's abstract page, arXiv:2506.08762v2):
  dataset  https://huggingface.co/datasets/SakanaAI/EDINET-Bench   (Public Data License 1.0)
  code     https://github.com/SakanaAI/EDINET-Bench                (Apache-2.0)

The parquet files are not committed (data/edinet_bench/ is git-ignored). Run
  python -m experiment.edinet.data download
to fetch them.

Test-set guard: this project pre-registers its analysis. `load("test")` raises unless the caller passes
allow_test=True, and nothing in this package does so. The confirmatory run will be a separate, explicit script
written after the research design is committed and confirmed.
"""
import json
import os
import sys
import urllib.request

import pandas as pd

DIR = "data/edinet_bench"
BASE = "https://huggingface.co/datasets/SakanaAI/EDINET-Bench/resolve/main/fraud_detection"
FILES = {"train": "train-00000-of-00001.parquet", "test": "test-00000-of-00001.parquet"}
SHEETS = ["summary", "bs", "pl", "cf", "text"]  # order used for the "all inputs" setting


def path(split):
    return f"{DIR}/fraud_detection_{split}.parquet"


def download(splits=("train",)):
    os.makedirs(DIR, exist_ok=True)
    for s in splits:
        if not os.path.exists(path(s)):
            print(f"downloading {s} ...", file=sys.stderr)
            urllib.request.urlretrieve(f"{BASE}/{FILES[s]}", path(s))


def load(split="train", allow_test=False):
    if split != "train" and not allow_test:
        raise RuntimeError("The test split is locked until the research design is committed and confirmed.")
    df = pd.read_parquet(path(split))
    meta = pd.DataFrame([json.loads(m) for m in df["meta"]])
    df["company"] = meta["会社名"].values
    df["fy_start"] = meta["当事業年度開始日"].values
    df["fy_end"] = meta["当事業年度終了日"].values
    df["fy"] = df["fy_start"].str[:4].astype(int)
    df["gaap"] = meta["会計基準"].values
    return df


def table(row, sheet):
    """One table column (summary / bs / pl / cf) as {account: {year_key: float}}; '－' and blanks dropped."""
    out = {}
    for k, v in json.loads(row[sheet]).items():
        if not isinstance(v, dict):
            continue
        vals = {}
        for y, x in v.items():
            try:
                vals[y] = float(x)
            except (TypeError, ValueError):
                pass
        if vals:
            out[k] = vals
    return out


def text_sections(row):
    return json.loads(row["text"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "download":
        download()
        d = load()
        print(d.shape, d["label"].value_counts().to_dict(), "companies:", d["edinet_code"].nunique())
