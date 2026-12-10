"""Sơ đồ luồng thực hiện, khổ ngang 16:9: chuẩn bị dữ liệu -> fine-tune -> đánh giá.

Chữ 11 pt (nhỏ hơn quy định 14 pt của mẫu báo cáo; dùng cho slide / bài báo khổ ngang).
Nền nhạt chỉ để dễ nhìn; ý nghĩa luôn có chữ đi kèm và nét viền đen nên in trắng đen vẫn đọc được.

Chạy: python -I -X utf8 scripts/ve_luong_16x9.py
Ra   : docs/hinh/luong_16x9.png (300 dpi) và .pdf (vector)
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.style.use(str(Path.home() / ".claude/skills/sci-figure/bao_cao.mplstyle"))
plt.rcParams.update({"font.size": 11, "axes.labelsize": 11,
                     "savefig.bbox": "standard", "savefig.pad_inches": 0.0})  # giữ đúng 24 x 13,5 cm
OUT = Path(__file__).resolve().parent.parent / "docs/hinh"

W, H = 24.0, 13.5                    # cm, tỷ lệ 16:9
INK, LINE = "#111111", 1.1
TINT = {"A": "#E6EEF8", "B": "#E7F3E4", "C": "#FBEFDD"}
GRAY = "#DADADA"

fig = plt.figure(figsize=(W / 2.54, H / 2.54))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def rbox(x, y, w, h, fc, lw=LINE, r=0.2, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=INK, lw=lw, zorder=z))


def arrow(p, q, dashed=False, lw=LINE):
    ax.annotate("", xy=q, xytext=p, zorder=1,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=INK, shrinkA=0, shrinkB=0,
                                linestyle=(0, (4, 3)) if dashed else "-", mutation_scale=13))


PW, GAPX = 7.2, 0.8                  # bề rộng khối, khoảng hở giữa các khối
PY0, PY1 = 3.0, 13.1                 # đáy / đỉnh khối
BW = PW - 0.8                        # bề rộng ô trong khối
panels = {}


def panel(key, x, title, items, heights):
    rbox(x, PY0, PW, PY1 - PY0, TINT[key], lw=1.0, r=0.35, z=0)
    ax.text(x + 0.35, PY1 - 0.75, title, ha="left", va="baseline", fontweight="bold", fontsize=12)
    n, gap = len(items), 0.55
    top = PY1 - 1.15
    # căn đều các ô trong phần còn lại của khối
    free = (top - PY0 - 0.3) - sum(heights)
    gap = free / (n - 1) if n > 1 else 0
    boxes, y = [], top
    for text, h in zip(items, heights):
        rbox(x + 0.4, y - h, BW, h, "white")
        ax.text(x + 0.4 + BW / 2, y - h / 2, text, ha="center", va="center", linespacing=1.2, zorder=3)
        boxes.append(dict(t=y, b=y - h, cx=x + 0.4 + BW / 2))
        y -= h + gap
    for u, v in zip(boxes, boxes[1:]):
        arrow((u["cx"], u["b"]), (v["cx"], v["t"]))
    panels[key] = dict(x=x, boxes=boxes)


XA = 0.4
XB = XA + PW + GAPX
XC = XB + PW + GAPX

panel("A", XA, "A. Chuẩn bị dữ liệu", [
    "Kho 3.927 thủ tục\n(dichvucong.gov.vn);\ntách bước và nhánh",
    "Sinh nhãn bạc: bước, nhánh,\ntrích dẫn (NotebookLM / LLM)",
    "Sinh câu hỏi theo từng bước;\nlọc vòng đi-vòng-về",
    "Chia train / dev theo thủ tục;\nloại thủ tục có trong bộ eval",
], [1.55] * 4)

panel("B", XB, "B. Fine-tune", [
    "Mẫu huấn luyện kiểu RAFT: thủ tục\nđúng, thẻ nhiễu gần nhất,\nxáo thứ tự ứng viên",
    "Tầng 1: chọn thủ tục\nBM25 + BGE-M3, reranker (LoRA),\ntừ chối theo chênh điểm",
    "Tầng 2: chọn bước (Qwen3-4B\nQLoRA); đầu ra JSON: nhánh,\nbước, bước kế hoặc hỏi lại /\ntừ chối",
], [2.05, 2.05, 2.3])

panel("C", XC, "C. Đánh giá", [
    "Chạy hệ thống và ba baseline\n(BM25, vị trí, TF-IDF)",
    "Tầng 1: Recall@1, Recall@10, MRR",
    "Tầng 2: đúng bước, bước kế, lệch ±1,\nF1 hỏi lại / từ chối",
    "Khoảng tin cậy bootstrap\ntheo thủ tục",
], [1.55] * 4)

# mũi tên giữa các khối
ymid = (PY0 + PY1) / 2
arrow((XA + PW, ymid), (XB, ymid), lw=1.8)
arrow((XB + PW, ymid), (XC, ymid), lw=1.8)

# thanh bộ test vàng ở đáy
bx, by, bw, bh = XA, 0.35, XC + PW - XA, 1.75
rbox(bx, by, bw, bh, GRAY, lw=1.4, r=0.25)
ax.text(bx + bw / 2, by + bh / 2,
        "Bộ test vàng do người làm: gán tay lại 200–300 mẫu (hai người, hệ số kappa) "
        "và 50–150 câu hỏi do người viết\nChỉ dùng để đánh giá, không đưa vào huấn luyện",
        ha="center", va="center", linespacing=1.35, zorder=3)
arrow((XA + PW / 2, PY0), (XA + PW / 2, by + bh), dashed=True)      # lấy mẫu từ kho thủ tục
arrow((XC + PW / 2, by + bh), (XC + PW / 2, PY0))                    # dùng cho đánh giá

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "luong_16x9.png", dpi=300, facecolor="white")
fig.savefig(OUT / "luong_16x9.pdf", facecolor="white")
print("Đã ghi", OUT / "luong_16x9.png", f"({W} x {H} cm, 16:9)")
