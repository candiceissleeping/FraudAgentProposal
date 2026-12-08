"""Tally, for every analyst question, where a source for it can be found.

Usage: python tally_sources.py <results_dir>
Reads <results_dir>/labels.csv (primary source per question part), prior_transcript_check.csv and news_check.csv
(manual Y/P/N verdicts for the 120 parts whose primary source is P, E or A). Writes <results_dir>/source_tally.csv
and source_tally.md.

Source order (first one that has it wins):
  1 remarks   today's prepared remarks (primary R)
  2 qa        earlier in today's Q&A (primary Q)
  3 prior     the four earlier earnings-call transcripts
  4 news      company-tagged RavenPack news, 90 days before the call
  5 none      none of the above
Y = same subject and angle found; P = subject only; N = not found. Parts with primary R or Q were not checked
against prior transcripts or news.
"""
import collections
import csv
import os
import sys

d = sys.argv[1]
lab = list(csv.DictReader(open(os.path.join(d, "labels.csv"))))
key = lambda r: (r["symbol"], r["date"], r["question"], r["part"])
prior = {key(r): r["found"] for r in csv.DictReader(open(os.path.join(d, "prior_transcript_check.csv")))}
news = {key(r): r["found"] for r in csv.DictReader(open(os.path.join(d, "news_check.csv")))}


def first(r, strict):
    ok = ("Y",) if strict else ("Y", "P")
    if r["primary"] == "R":
        return "remarks"
    if r["primary"] == "Q":
        return "qa"
    if prior[key(r)] in ok:
        return "prior"
    if news[key(r)] in ok:
        return "news"
    return "none"


out = []
for r in lab:
    k = key(r)
    out.append(dict(symbol=r["symbol"], date=r["date"], question=r["question"], part=r["part"], primary=r["primary"],
                    prior=prior.get(k, "-"), news=news.get(k, "-"), first_strict=first(r, True),
                    first_loose=first(r, False)))
with open(os.path.join(d, "source_tally.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)

ORDER = ["remarks", "qa", "prior", "news", "none"]
ZH = {"remarks": "本場開場簡報", "qa": "本場前面的問答", "prior": "前四場法說會逐字稿", "news": "新聞（前90天）",
      "none": "都找不到"}
syms = sorted({r["symbol"] for r in out})
L = ["# 每題出處統計", "", f"共 {len(out)} 個問題片段。依序找第一個有出處的來源。",
     "嚴格＝主題與角度都對上（Y）；寬鬆＝主題對上也算（Y 或 P）。", ""]
for mode in ("strict", "loose"):
    c = collections.Counter((r["symbol"], r[f"first_{mode}"]) for r in out)
    L += [f"## {'嚴格' if mode == 'strict' else '寬鬆'}", "", "| 出處 | " + " | ".join(syms) + " | 合計 | % |",
          "|---|" + "---|" * (len(syms) + 2)]
    for s in ORDER:
        n = sum(c[(y, s)] for y in syms)
        L.append(f"| {ZH[s]} | " + " | ".join(str(c[(y, s)]) for y in syms) + f" | {n} | {100 * n / len(out):.0f}% |")
    L.append("")

chk = [r for r in out if r["primary"] in "PEA"]
L += ["## 120 題非本場來源（P/E/A）：逐字稿與新聞交叉", "", "| 先前逐字稿 \\ 新聞 | Y | P | N |", "|---|---|---|---|"]
c = collections.Counter((r["prior"], r["news"]) for r in chk)
for a in "YPN":
    L.append(f"| {a} | " + " | ".join(str(c[(a, b)]) for b in "YPN") + " |")
L += ["", "| 主要來源 | 逐字稿Y | 逐字稿P | 逐字稿N | 新聞Y | 新聞P | 新聞N | 兩者皆N |", "|---|---|---|---|---|---|---|---|"]
for p in "PEA":
    rs = [r for r in chk if r["primary"] == p]
    cp = collections.Counter(r["prior"] for r in rs)
    cn = collections.Counter(r["news"] for r in rs)
    both = sum(r["prior"] == "N" and r["news"] == "N" for r in rs)
    L.append(f"| {p} ({len(rs)}) | {cp['Y']} | {cp['P']} | {cp['N']} | {cn['Y']} | {cn['P']} | {cn['N']} | {both} |")
open(os.path.join(d, "source_tally.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
