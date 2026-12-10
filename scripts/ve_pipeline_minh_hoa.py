"""Hình tổng quan kiểu bài báo (16:9): chuẩn bị dữ liệu -> fine-tune -> đánh giá, vẽ bằng biểu tượng.

Mọi hình trong ảnh là MINH HỌA, không phải số liệu thật (cột, đường cong chỉ để gợi ý ý nghĩa).
Chạy: python -I -X utf8 scripts/ve_pipeline_minh_hoa.py
Ra   : docs/hinh/luong_minh_hoa.png (300 dpi) và .pdf
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from cycler import cycler
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

plt.style.use(str(Path.home() / ".claude/skills/sci-figure/bao_cao.mplstyle"))
plt.rcParams.update({"font.size": 10, "savefig.bbox": "standard", "savefig.pad_inches": 0.0,
                     "axes.prop_cycle": cycler(color=["#1a1a1a"]), "lines.linestyle": "-"})  # bỏ chu kỳ kiểu nét của style
OUT = Path(__file__).resolve().parent.parent / "docs/hinh"

W, H = 24.0, 13.5
INK = "#1a1a1a"
TINT = {"A": "#E6EEF8", "B": "#E7F3E4", "C": "#FBEFDD"}
BLUE, GREEN, ORANGE, PURPLE, GOLD, GRAY, LGRAY = "#BCD2EE", "#BFE0B8", "#F4CF9A", "#DCD3EE", "#F2D675", "#DADADA", "#EEEEEE"

fig = plt.figure(figsize=(W / 2.54, H / 2.54))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


# ---------- hàm vẽ cơ bản ----------
def txt(x, y, s, size=10, w="normal", ha="center", va="center", st="normal", z=6):
    ax.text(x, y, s, fontsize=size, fontweight=w, ha=ha, va=va, fontstyle=st, linespacing=1.15, zorder=z, color=INK)


def rbox(x, y, w, h, fc="white", lw=1.0, r=0.15, ls="-", z=3, ec=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def arrow(p, q, dashed=False, lw=1.1, z=2):
    ax.annotate("", xy=q, xytext=p, zorder=z,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=INK, shrinkA=0, shrinkB=0, mutation_scale=12,
                                linestyle=(0, (4, 3)) if dashed else "-"))


def elbow(p, q, ymid, dashed=False):
    ax.plot([p[0], p[0], q[0]], [p[1], ymid, ymid], color=INK, lw=1.1, zorder=2, marker="None",
            ls=(0, (4, 3)) if dashed else "-")
    arrow((q[0], ymid), q, dashed)


def cyl(cx, cy, w, h, fc, ry=0.2):
    ax.add_patch(Ellipse((cx, cy - h / 2 + ry), w, 2 * ry, fc=fc, ec=INK, lw=1.0, zorder=2))
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + ry), w, h - 2 * ry, fc=fc, ec="none", zorder=2))
    for sx in (cx - w / 2, cx + w / 2):
        ax.plot([sx, sx], [cy - h / 2 + ry, cy + h / 2 - ry], color=INK, lw=1.0, zorder=3, marker="None")
    ax.add_patch(Ellipse((cx, cy + h / 2 - ry), w, 2 * ry, fc=fc, ec=INK, lw=1.0, zorder=4))


def mark(cx, cy, kind):
    ax.add_patch(Circle((cx, cy), 0.2, fc="white", ec=INK, lw=1.0, zorder=7))
    if kind == "check":
        ax.plot([cx - 0.09, cx - 0.02, cx + 0.11], [cy, cy - 0.08, cy + 0.09], color=INK, lw=1.6, zorder=8, marker="None")
    else:
        ax.plot([cx - 0.08, cx + 0.08], [cy - 0.08, cy + 0.08], color=INK, lw=1.3, zorder=8, marker="None")
        ax.plot([cx - 0.08, cx + 0.08], [cy + 0.08, cy - 0.08], color=INK, lw=1.3, zorder=8, marker="None")


def doc(x, y, w, h, fc="white", lines=3, ls="-", lw=1.0, z=3):
    f = min(w, h) * 0.28
    ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - f), (x + w - f, y + h), (x, y + h)],
                         closed=True, fc=fc, ec=INK, lw=lw, ls=ls, zorder=z))
    ax.add_patch(Polygon([(x + w - f, y + h), (x + w - f, y + h - f), (x + w, y + h - f)], closed=True,
                         fc=LGRAY, ec=INK, lw=0.8, zorder=z + 1))
    for i in range(lines):
        ly = y + h - f - 0.2 - i * (h - f - 0.3) / max(lines, 1)
        ax.plot([x + 0.15, x + w - 0.15], [ly, ly], color="#777", lw=0.8, zorder=z + 1, marker="None")


def bubble(x, y, w, h, s, fc="white", size=9.5):
    ax.add_patch(Polygon([(x + 0.2, y + 0.02), (x + 0.1, y - 0.25), (x + 0.5, y + 0.02)], closed=True,
                         fc=fc, ec=INK, lw=1.0, zorder=2))
    rbox(x, y, w, h, fc, r=0.2, z=3)
    txt(x + w / 2, y + h / 2, s, size=size)


def person(cx, cy, s=1.0):
    rbox(cx - 0.33 * s, cy - 0.5 * s, 0.66 * s, 0.62 * s, "#9DB7D8", r=0.25 * s, z=3)
    ax.add_patch(Circle((cx, cy + 0.33 * s), 0.21 * s, fc="#F0D9C0", ec=INK, lw=1.0, zorder=4))


def funnel(cx, cy, w, h, fc=ORANGE):
    pts = [(cx - w / 2, cy + h / 2), (cx + w / 2, cy + h / 2), (cx + w * 0.1, cy - h * 0.05),
           (cx + w * 0.1, cy - h / 2), (cx - w * 0.1, cy - h / 2), (cx - w * 0.1, cy - h * 0.05)]
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=INK, lw=1.0, zorder=3))


def star(cx, cy, r, fc=GOLD):
    a = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 11)[:-1]
    rad = np.where(np.arange(10) % 2 == 0, r, r * 0.45)
    ax.add_patch(Polygon(np.c_[cx + rad * np.cos(a), cy + rad * np.sin(a)], closed=True, fc=fc, ec=INK, lw=1.1, zorder=3))


def sparkle(cx, cy, r):
    k = 0.28 * r
    ax.add_patch(Polygon([(cx, cy + r), (cx + k, cy + k), (cx + r, cy), (cx + k, cy - k), (cx, cy - r),
                          (cx - k, cy - k), (cx - r, cy), (cx - k, cy + k)], closed=True, fc=GOLD, ec=INK, lw=0.8, zorder=5))


def dot(cx, cy, n, r=0.25, fc="white", bold=False, lw=1.0):
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec=INK, lw=lw, zorder=4))
    txt(cx, cy - 0.01, str(n), size=9.5, w="bold" if bold else "normal")


def pill(cx, cy, w, h, s, fc="white", size=9.5, lw=1.0, ls="-"):
    rbox(cx - w / 2, cy - h / 2, w, h, fc, lw=lw, r=h / 2, ls=ls)
    txt(cx, cy, s, size=size)


def panel(x, title, tint):
    rbox(x, 3.35, {"A": 8.7, "B": 8.0, "C": 6.1}[title[0]], 9.85, tint, lw=1.0, r=0.35, z=0)
    txt(x + 0.3, 12.78, title, size=12, w="bold", ha="left")


# ---------- khối A: chuẩn bị dữ liệu ----------
XA, XB, XC = 0.3, 9.3, 17.6
panel(XA, "A. Chuẩn bị dữ liệu", TINT["A"])

# hàng 1: kho thủ tục -> tách bước, nhánh
cyl(1.7, 11.3, 1.5, 1.5, BLUE)
txt(1.7, 10.2, "3.927 thủ tục", size=10)
arrow((2.6, 11.3), (4.3, 11.3))
doc(4.4, 10.5, 1.5, 1.8, "white", lines=4)
arrow((6.0, 11.3), (6.55, 11.3))
dot(6.85, 11.3, 1)
for (x, y) in [(7.7, 11.8), (7.7, 10.8)]:
    ax.plot([7.08, x - 0.22], [11.3, y], color=INK, lw=1.0, zorder=2, marker="None")
dot(7.7, 11.8, 2)
dot(7.7, 10.8, 2, fc=LGRAY)
ax.plot([7.92, 8.28], [11.8, 11.8], color=INK, lw=1.0, zorder=2, marker="None")
dot(8.5, 11.8, 3)
txt(7.5, 10.2, "bước và nhánh", size=10)
elbow((8.5, 10.4 - 0.45), (1.7, 8.95), 9.75)

# hàng 2: LLM -> nhãn bạc + câu hỏi -> lọc
rbox(0.8, 7.45, 1.9, 1.5, PURPLE, r=0.2)
txt(1.75, 8.2, "LLM", size=12, w="bold")
sparkle(2.45, 8.8, 0.22)
txt(1.75, 7.1, "NotebookLM / LLM", size=9)
ax.add_patch(Polygon([(3.5, 8.9), (3.75, 9.25), (5.7, 9.25), (5.7, 8.55), (3.75, 8.55)], closed=True,
                     fc="#E8E8E8", ec=INK, lw=1.0, zorder=3))
ax.add_patch(Circle((3.78, 8.9), 0.07, fc="white", ec=INK, lw=0.8, zorder=4))
txt(4.9, 8.9, "nhãn bạc", size=9.5)
bubble(3.5, 7.2, 2.2, 0.7, "câu hỏi", size=9.5)
arrow((2.75, 8.35), (3.45, 8.85))
arrow((2.75, 8.05), (3.45, 7.6))
funnel(7.7, 8.2, 1.5, 1.3)
txt(7.7, 9.25, "lọc đi-vòng-về", size=9.5)
arrow((5.75, 8.9), (7.05, 8.5))
arrow((5.75, 7.55), (7.05, 7.9))

# hàng 3: chia theo thủ tục
arrow((7.7, 7.5), (7.7, 5.75))
for (x0, w_, fc, hatch, lab) in [(0.9, 5.0, "white", ".", "train"), (5.9, 1.2, LGRAY, None, "dev"), (7.1, 1.3, GRAY, "///", "eval (loại)")]:
    ax.add_patch(Rectangle((x0, 4.9), w_, 0.8, fc=fc, ec=INK, lw=1.0, hatch=hatch, zorder=3))
    txt(x0 + w_ / 2, 4.5, lab, size=9.5)
txt(4.65, 3.9, "chia theo thủ tục", size=10, st="italic")

# ---------- khối B: fine-tune ----------
panel(XB, "B. Fine-tune", TINT["B"])
# hàng 1: mẫu RAFT
bubble(9.7, 10.95, 1.6, 0.7, "câu hỏi", size=9.5)
arrow((11.35, 11.3), (11.9, 11.3))
for x, kind, ls_, lw_ in [(12.0, "cross", "--", 1.0), (13.6, "check", "-", 2.0), (15.2, "cross", "--", 1.0)]:
    doc(x, 10.5, 1.3, 1.6, "white", lines=3, ls=ls_, lw=lw_)
    mark(x + 1.3, 12.1, kind)
txt(14.25, 10.1, "1 đúng + thẻ nhiễu, xáo thứ tự", size=9.5)
arrow((13.3, 9.85), (13.3, 9.0))

# hàng 2: tầng 1
txt(9.6, 9.3, "Tầng 1", size=10.5, w="bold", ha="left")
for y, lab in [(8.45, "BM25"), (7.65, "BGE-M3")]:
    rbox(10.0, y, 1.4, 0.55, GREEN, r=0.1)
    txt(10.7, y + 0.275, lab, size=9)
rbox(12.3, 7.7, 1.5, 0.9, GREEN, r=0.12)
txt(13.05, 8.15, "rerank\n(LoRA)", size=9)
arrow((11.45, 8.72), (12.25, 8.35))
arrow((11.45, 7.92), (12.25, 8.0))
arrow((13.85, 8.15), (14.55, 8.15))
for i, (w_, fc) in enumerate([(2.0, "#777777"), (1.45, "#CCCCCC"), (1.05, "#CCCCCC"), (0.7, "#CCCCCC")]):
    ax.add_patch(Rectangle((14.7, 8.65 - i * 0.4), w_, 0.28, fc=fc, ec=INK, lw=0.8, zorder=3))
ax.plot([16.45, 16.45], [7.4, 8.95], color=INK, lw=1.0, ls=(0, (3, 2)), zorder=4, marker="None")
pill(15.75, 6.9, 2.5, 0.9, "từ chối nếu\nchênh điểm thấp", fc="white", size=8.5)

# hàng 3: tầng 2
txt(9.6, 6.55, "Tầng 2", size=10.5, w="bold", ha="left")
elbow((13.05, 7.65), (11.7, 5.85), 6.65)
rbox(10.0, 4.2, 2.2, 1.6, PURPLE, r=0.2)
txt(11.1, 5.0, "Qwen3-4B\nQLoRA", size=10, w="bold")
rbox(10.15, 5.8, 1.0, 0.3, GOLD, r=0.06, z=4)
txt(10.65, 5.95, "LoRA", size=8.5, z=7)
txt(11.1, 3.85, "chọn bước", size=9.5)
arrow((12.25, 5.0), (13.2, 5.3))
for i in range(4):
    cx = 13.65 + i * 0.85
    dot(cx, 5.5, i + 1, fc=GRAY if i == 1 else "white", bold=(i == 1), lw=2.0 if i == 1 else 1.0)
    if i < 3:
        ax.plot([cx + 0.26, cx + 0.59], [5.5, 5.5], color=INK, lw=1.0, zorder=2, marker="None")
ax.add_patch(Polygon([(14.5 - 0.12, 6.0), (14.5 + 0.12, 6.0), (14.5, 5.83)], closed=True, fc=INK, ec=INK, zorder=5))
pill(14.2, 4.55, 1.35, 0.5, "hỏi lại", size=9)
pill(15.75, 4.55, 1.35, 0.5, "từ chối", size=9)
txt(15.0, 4.55, "/", size=10)

# ---------- khối C: đánh giá ----------
panel(XC, "C. Đánh giá", TINT["C"])
ax.plot([18.4, 18.4, 22.8], [12.15, 10.35, 10.35], color=INK, lw=1.0, zorder=3, marker="None")
for x, h, hatch, fc in [(18.8, 1.0, "///", "white"), (19.5, 1.25, "\\\\\\", "white"), (20.2, 0.9, "...", "white"), (21.3, 1.75, None, "#777777")]:
    ax.add_patch(Rectangle((x, 10.35), 0.55, h, fc=fc, ec=INK, lw=1.0, hatch=hatch, zorder=3))
    ax.plot([x + 0.275] * 2, [10.35 + h - 0.18, 10.35 + h + 0.18], color=INK, lw=1.0, zorder=4, marker="None")
    for yy in (10.35 + h - 0.18, 10.35 + h + 0.18):
        ax.plot([x + 0.15, x + 0.4], [yy, yy], color=INK, lw=1.0, zorder=4, marker="None")
txt(20.65, 9.85, "hệ thống so với 3 baseline\n(hình minh họa)", size=9)

txt(19.2, 9.0, "Tầng 1", size=10, w="bold")
txt(22.1, 9.0, "Tầng 2", size=10, w="bold")
for i, s in enumerate(["Recall@1", "Recall@10", "MRR"]):
    pill(19.2, 8.4 - i * 0.6, 2.5, 0.46, s, size=9.5)
for i, s in enumerate(["Đúng bước", "Bước kế", "F1 hỏi lại"]):
    pill(22.1, 8.4 - i * 0.6, 2.5, 0.46, s, size=9.5)
arrow((20.65, 6.85), (20.65, 6.15))

xs = np.linspace(-3, 3, 80)
ys = np.exp(-xs ** 2 / 2)
mx = lambda v: 20.65 + v * 0.65
my = lambda v: 4.85 + v * 1.1
ax.fill(np.r_[mx(xs), mx(xs[-1]), mx(xs[0])], np.r_[my(ys), 4.85, 4.85], fc="#F0DDBB", ec=INK, lw=1.0, zorder=3)
ax.plot([mx(-1.2), mx(1.2)], [4.5, 4.5], color=INK, lw=1.6, zorder=4, marker="None")
for v in (-1.2, 1.2):
    ax.plot([mx(v)] * 2, [4.38, 4.62], color=INK, lw=1.6, zorder=4, marker="None")
ax.add_patch(Circle((mx(0), 4.5), 0.1, fc=INK, ec=INK, zorder=5))
txt(20.65, 3.9, "khoảng tin cậy bootstrap\ntheo thủ tục", size=9.5)

# mũi tên giữa các khối
arrow((9.0, 8.2), (9.28, 8.2), lw=1.8)
arrow((17.3, 8.2), (17.58, 8.2), lw=1.8)

# ---------- dải bộ test vàng ----------
rbox(0.3, 0.3, 23.4, 2.65, GRAY, lw=1.3, r=0.3, z=0)
person(0.95, 1.95)
person(1.75, 1.95)
arrow((2.35, 1.95), (3.0, 1.95))
doc(3.1, 1.35, 0.9, 1.2, "white", lines=3)
mark(4.0, 2.55, "check")
txt(2.4, 0.78, "gán tay lại 200–300 mẫu\n(hai người, hệ số κ)", size=9.5)
txt(5.0, 1.95, "+", size=18, w="bold")
for i, (bx, by) in enumerate([(5.6, 1.7), (6.3, 1.95), (7.0, 1.7)]):
    bubble(bx, by, 0.85, 0.55, "?", size=10)
txt(6.5, 0.78, "50–150 câu hỏi\ndo người viết", size=9.5)
arrow((8.3, 1.95), (19.4, 1.95), lw=1.4)
txt(13.9, 2.4, "chỉ dùng để đánh giá, không đưa vào huấn luyện", size=10, st="italic")
star(20.2, 1.95, 0.55)
txt(22.0, 1.95, "Bộ test vàng", size=11, w="bold")
arrow((1.4, 3.35), (1.4, 2.65), dashed=True)
arrow((20.2, 2.55), (20.2, 3.33), lw=1.4)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "luong_minh_hoa.png", dpi=300, facecolor="white")
fig.savefig(OUT / "luong_minh_hoa.pdf", facecolor="white")
print("Đã ghi", OUT / "luong_minh_hoa.png")
