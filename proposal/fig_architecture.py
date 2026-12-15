"""Draw Figure 3.1 (agent architecture) to proposal/src/fig/architecture.png."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

for f in font_manager.findSystemFonts():
    if "NotoSansCJK-Regular" in f or "NotoSansCJK-Medium" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Noto Sans CJK TC", "Noto Sans CJK JP", "sans-serif"]

OUT = Path(__file__).parent / "src" / "fig" / "architecture.png"
OUT.parent.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(10, 7.0), dpi=200)
ax.set_xlim(0, 100)
ax.set_ylim(0, 70)
ax.axis("off")

INK, MUTED, ACCENT, FILL, LINE = "#222222", "#555555", "#1f4e79", "#f2f2f2", "#888888"


def rbox(x, y, w, h, fc="white", ec=LINE, lw=1.0, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.0", fc=fc, ec=ec, lw=lw, ls=ls))


def label(x, y, t, size=9.5, bold=False, color=INK, ha="center"):
    ax.text(x, y, t, ha=ha, va="center", fontsize=size, color=color, weight="bold" if bold else "normal", linespacing=1.35)


def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12, lw=1.1, color=MUTED))


# data & evidence
rbox(1, 50.5, 98, 18.5)
label(50, 66.4, "Data & Evidence", 10.5, True)
for i, t in enumerate(["10-K（化名）", "財務數字", "同業 10-K", "8-K、委託書、SEC 意見信"]):
    x = 3 + i * 24
    rbox(x, 57.5, 22, 5.5, fc=FILL)
    label(x + 11, 60.25, t, 9.3)
label(50, 53.2, "記憶控制：全部化名＋只用申報日前的資料", 9.6, True, color=ACCENT)
arrow(50, 50.1, 50, 47.6)

# audit workflow
rbox(1, 31, 98, 16)
label(4, 44.6, "Audit Workflow（PCAOB）", 10.5, True, ha="left")
steps = [("Step 1 找風險", "AS 2110"), ("Step 2 設想造假", "AS 2401"),
         ("Step 3 查證據", "AS 2305/2501/1105"), ("Step 4 整體評估", "AS 2810")]
for i, (t, b) in enumerate(steps):
    x = 3 + i * 19.5
    rbox(x, 33, 16.5, 8.5, ec=ACCENT, lw=1.3)
    if i == 3:
        label(x + 8.25, 39.6, t, 9.8, True)
        label(x + 8.25, 37.0, b, 8.6, color=MUTED)
        label(x + 8.25, 34.5, "程式算分＋基準率加權", 8.4, color=ACCENT)
    else:
        label(x + 8.25, 38.9, t, 9.8, True)
        label(x + 8.25, 35.4, b, 8.6, color=MUTED)
    arrow(x + 16.9, 37.25, x + 19.1, 37.25)
rbox(81, 33, 16, 8.5, ec=ACCENT, lw=1.3)
label(89, 38.9, "舞弊機率", 9.8, True)
label(89, 35.4, "＋證據清單", 8.6, color=MUTED)

# methodology modules
label(97, 27, "Methodology Modules", 10.5, True, ha="right")
mods = [  # x, y, title, ref, target step index
    (3, 15, "造假手法", "COSO、ACFE", 0),
    (22.5, 15, "動機與機會", "舞弊三角", 1),
    (42, 19, "數字對照", "Brazel 2009", 2),
    (42, 10.5, "外部證據", "AS 1105、Karpoff & Lou", 2),
    (42, 2, "同業 MD&A 對照", "Hoberg & Lewis 2017", 2),
]
for x, y, t, r, k in mods:
    rbox(x, y, 16.5, 7, fc=FILL)
    label(x + 8.25, y + 4.6, t, 9.6, True)
    label(x + 8.25, y + 1.9, r, 7.9 if len(r) > 18 else 8.4, color=MUTED)
for k in (0, 1):
    cx = 3 + k * 19.5 + 8.25
    arrow(cx, 22.4, cx, 32.6)
arrow(50.25, 26.4, 50.25, 32.6)
label(11.25, 12.4, "用於 Step 1、2", 8.6, color=MUTED)
label(30.75, 12.4, "用於 Step 2、4（權重）", 8.6, color=MUTED)
label(60.5, 14, "三項皆用於 Step 3", 8.6, color=MUTED, ha="left")

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print("saved", OUT)
