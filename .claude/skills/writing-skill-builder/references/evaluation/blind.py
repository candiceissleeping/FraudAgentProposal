"""把兩份成品匿名為甲、乙，並寫下對應表。

用法：python3 blind.py <outdir> <TID> <A 的檔案> <B 的檔案> [A 的名稱] [B 的名稱]
例：python3 blind.py runs/r1 T1 runs/r1/T1.txt runs/r1/T1_direct.txt 思考生成 直接生成
"""
import json, os, shutil, sys

if len(sys.argv) < 5:
    sys.exit(__doc__)
out, tid, fa, fb = sys.argv[1:5]
km_path = f"{out}/_keymap.json"
if not os.path.exists(km_path):
    sys.exit(f"找不到 {km_path}：請先對這個 outdir 執行 gen.py。")
keymap = json.load(open(km_path, encoding="utf-8"))
if tid not in keymap:
    sys.exit(f"{tid} 不在 {km_path} 裡；tasks.json 裡有的是：{', '.join(keymap)}")
for f in (fa, fb):
    if not os.path.exists(f):
        sys.exit(f"找不到成品檔：{f}")
na = sys.argv[5] if len(sys.argv) > 5 else "A"
nb = sys.argv[6] if len(sys.argv) > 6 else "B"
order = keymap[tid]
files = {"A": (fa, na), "B": (fb, nb)}
lines = []
for label, key in zip(["甲", "乙"], order):
    path, name = files[key]
    shutil.copy(path, f"{out}/blind/{tid}_{label}.txt")
    lines.append(f"- {label}：{name}")
open(f"{out}/keymap_{tid}.md", "w", encoding="utf-8").write(f"# {tid} 對應表\n\n" + "\n".join(lines) + "\n")
print(tid, lines)
