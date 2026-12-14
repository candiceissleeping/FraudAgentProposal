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

fig, ax = plt.subplots(figsize=(10, 6.4), dpi=200)
ax.set_xlim(0, 100)
ax.set_ylim(0, 64)
ax.axis("off")

INK, MUTED, ACCENT, FILL, FILL2 = "#222222", "#555555", "#1f4e79", "#eef3f8", "#f6f6f6"


def box(x, y, w, h, title, body="", fill=FILL, edge=ACCENT, tsize=11.5, bsize=9.2, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc=fill, ec=edge, lw=1.3, ls="--" if dashed else "-"))
    if body:
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="top", fontsize=tsize, color=INK, weight="bold")
        ax.text(x + w / 2, y + h - 6.2, body, ha="center", va="top", fontsize=bsize, color=MUTED, linespacing=1.45)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tsize, color=INK, weight="bold")


def arrow(x1, y1, x2, y2, both=False, color=INK):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>",
                                 mutation_scale=13, lw=1.2, color=color))


# input
box(0.5, 42, 13, 14, "輸入", "化名後的\nFY T 10-K")
steps = [
    ("步驟一\n找風險", "AS 2110\n選出 1–2 個\n高風險科目\n方法四、五"),
    ("步驟二\n想像手法", "AS 2401\n列出可能手法\n與應有痕跡\n方法一"),
    ("步驟三\n分析與查證", "AS 2305、2501、\n1105\n數字對照、估計\n跨文件核對\n方法二、三"),
    ("步驟四\n整體評估", "AS 2810\n發現是否一致\n偏向有利公司"),
]
xs = [17, 35, 53, 71]
for (t, b), x in zip(steps, xs):
    ax.add_patch(FancyBboxPatch((x, 36), 15, 24, boxstyle="round,pad=0.4,rounding_size=1.2", fc=FILL, ec=ACCENT, lw=1.3))
    ax.text(x + 7.5, 58.3, t, ha="center", va="top", fontsize=10.5, color=INK, weight="bold", linespacing=1.3)
    ax.text(x + 7.5, 50.2, b, ha="center", va="top", fontsize=8.6, color=MUTED, linespacing=1.45)
arrow(14, 49, 16.6, 49)
for a, b in zip(xs[:-1], xs[1:]):
    arrow(a + 15.5, 49, b - 0.4, 49)
box(89.5, 42, 10, 14, "輸出", "舞弊分數\n前兩項\n疑點與來源", tsize=10.5, bsize=8.6)
arrow(86.5, 49, 89.1, 49)

# bottom row
box(18, 6, 26, 17, "程式計算", "比率、成長率\n財務與非財務差距\n（代理人不自行算數）", fill=FILL2, edge=MUTED)
ax.add_patch(FancyBboxPatch((47, 2), 28, 26, boxstyle="round,pad=0.4,rounding_size=1.2", fc="white", ec=MUTED, lw=1.1, ls="--"))
ax.text(61, 26.3, "記憶控制：只收申報日前文件、一致化名", ha="center", va="center", fontsize=8.4, color=MUTED)
box(49, 4, 24, 19, "證據庫（EDGAR）", "10-Q、8-K、委託書\nSEC 意見函、XBRL\n同業 10-K\n檢索、讀取、財務、同業工具", fill=FILL2, edge=MUTED, bsize=8.6)
box(78, 6, 21, 17, "證據帳本", "每項發現的\n方向、金額、\n來源文件與位置", fill=FILL2, edge=MUTED, bsize=8.6)
arrow(42, 23.6, 55, 35.6, both=True, color=MUTED)
arrow(61, 28.6, 61, 35.6, both=True, color=MUTED)
arrow(67, 35.6, 82, 23.6, color=MUTED)
arrow(90, 23.6, 80, 35.6, color=MUTED)

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print("saved", OUT)
