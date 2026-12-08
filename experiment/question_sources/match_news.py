"""Check whether dated news headlines contain the outside events that analysts' questions drew on.

Usage: python match_news.py <news.csv> <labels.csv> <out.md> [days_before=90]
<news.csv> is a headline file with at least a date or timestamp column, an entity-name column and a headline
column (column names are matched loosely). <labels.csv> is results/question_sources/labels.csv.
external_events.json gives one hand-written keyword pattern per question whose primary source is outside the
company. For each, the script counts headlines about that company in the window before the call that match.
News files are licensed data: keep them and <out.md> out of git.
"""
import csv
import gzip
import datetime as dt
import json
import os
import re
import sys

ENTITY = {"AAPL": r"\bapple\b", "MSFT": "microsoft", "COST": "costco"}
RP_ID = {"D8442A": "AAPL", "228D42": "MSFT", "B8EF97": "COST"}  # RavenPack entity ids


def col(fields, *names):
    low = {f.lower(): f for f in fields}
    for n in names:
        if n in low:
            return low[n]
    for n in names:
        for k, f in low.items():
            if n in k:
                return f
    return None


def main(news_csv, labels_csv, out_md, days="90"):
    events = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "external_events.json")))
    opener = gzip.open if news_csv.endswith(".gz") else open
    rows = list(csv.DictReader(opener(news_csv, "rt", encoding="utf-8", errors="replace")))
    f = rows[0].keys()
    c_date = col(f, "rpa_date_utc", "timestamp_utc", "date")
    c_ent, c_head = col(f, "entity_name", "rp_entity_id"), col(f, "headline", "event_text")
    c_src = col(f, "source_name")
    print("columns used:", c_date, c_ent, c_head, c_src, "| rows:", len(rows))
    news = {s: [] for s in ENTITY}
    for r in rows:
        for s, pat in ENTITY.items():
            if RP_ID.get(r[c_ent]) == s or re.search(pat, r[c_ent] or "", re.I):
                news[s].append((dt.date.fromisoformat(r[c_date][:10]), r[c_head] or "", r.get(c_src) or ""))
    labels = {f"{r['symbol']}|{r['date']}|{r['question']}|{r['part']}": r for r in csv.DictReader(open(labels_csv))}
    L, found = ["# 外部事件能否在法說會前的新聞標題中找到\n"], 0
    for key, pat in events.items():
        sym, date, q, part = key.split("|")
        call = dt.date.fromisoformat(date)
        window = [(d, h, s) for d, h, s in news[sym] if call - dt.timedelta(days=int(days)) <= d < call]
        hits = sorted({(d, h, s) for d, h, s in window if re.search(pat, h, re.I)})
        found += bool(hits)
        L.append(f"\n## {sym} {date} 第 {q} 題第 {part} 小題（{'有' if key in labels else '無'}標籤）\n\n- 關鍵字：`{pat}`\n"
                 f"- 視窗內該公司標題 {len(window)} 則，符合 {len(hits)} 則")
        L += [f"  - {d} [{s}] {h}" for d, h, s in hits[-5:]]
    L.insert(1, f"{len(events)} 題中有 {found} 題在法說會前 {days} 天的標題裡找到符合關鍵字的新聞。"
                "關鍵字是人工寫的，符合不代表內容真的對應，需逐題看標題確認。\n")
    open(out_md, "w").write("\n".join(L) + "\n")
    print(L[1])


if __name__ == "__main__":
    main(*sys.argv[1:])
