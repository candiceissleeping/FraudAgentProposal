"""產生一輪測試的所有 prompt。

用法：python3 gen.py tasks.json
tasks.json 範例見 tasks.example.json。佔位符一律寫成 {{NAME}}，避免名稱互相包含時被誤換。
"""
import json, os, random, sys

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
here = os.path.dirname(os.path.abspath(__file__))
out = cfg["outdir"]
os.makedirs(f"{out}/blind", exist_ok=True)
os.makedirs(f"{out}/judge", exist_ok=True)
random.seed(cfg.get("seed", 0))
keymap = {}

def fill(text, rep):
    for k, v in rep.items():
        text = text.replace("{{" + k + "}}", v)
    return text

for t in cfg["tasks"]:
    tid = t["id"]
    rep = {
        "SKILLDIR": cfg["skilldir"], "OUTDIR": out, "TID": tid,
        "BRIEF": t["brief"], "ORIG": t["original"], "SCOPE": t.get("scope", "全文"),
        "KEY": cfg["thinking_key"], "BLIND": f"{out}/blind", "KEYMAP": f"{out}/keymap_{tid}.md",
    }
    for name in ["writer_thinking", "writer_direct", "simulator", "sim_map"]:
        s = open(f"{here}/{name}.txt", encoding="utf-8").read()
        open(f"{out}/{name}_{tid}.txt", "w", encoding="utf-8").write(fill(s, rep))
    s = open(f"{here}/judge_ab.txt", encoding="utf-8").read()
    for j in range(1, cfg.get("judges", 2) + 1):
        r = dict(rep, OUTFILE=f"{out}/judge/{tid}_j{j}.md")
        open(f"{out}/judge/prompt_{tid}_j{j}.txt", "w", encoding="utf-8").write(fill(s, r))
    keymap[tid] = random.choice([["A", "B"], ["B", "A"]])

json.dump(keymap, open(f"{out}/_keymap.json", "w", encoding="utf-8"), ensure_ascii=False)
print("prompts written to", out)
print("甲／乙 對應（A、B 是你在 blind.py 指定的兩份成品）：", keymap)
