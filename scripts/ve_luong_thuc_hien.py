"""Vẽ sơ đồ luồng thực hiện: chuẩn bị dữ liệu -> fine-tune -> đánh giá.

Theo quy cách hình của trường: chữ 14 pt (style bao_cao.mplstyle), nét đen nền trắng,
không vẽ tên hình trong ảnh (tên hình viết trong Word). Ô xám = bước do người làm; có chữ
mô tả đi kèm nên không chỉ dựa vào màu xám.

Chạy: python -I -X utf8 scripts/ve_luong_thuc_hien.py
Ra   : docs/hinh/luong_thuc_hien.png (300 dpi) và .pdf (vector)
"""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

STYLE = Path.home() / ".claude/skills/sci-figure/bao_cao.mplstyle"
OUT = Path(__file__).resolve().parent.parent / "docs/hinh"
plt.style.use(str(STYLE))

W, H = 15.6, 30.0                    # cm; H dư, được cắt đúng nội dung ở cuối
X0, X1 = 0.7, 14.3                   # lề trong của các ô
MID = (X0 + X1) / 2
COL_W = 6.4
XL, XR = X0, X1 - COL_W              # cột trái, cột phải
BUS_X = 14.95                        # đường dẫn bộ test vàng sang phần đánh giá
LINE = 1.2
GAP = 0.45                           # khoảng cách dọc giữa các ô
GRAY = "#E3E3E3"

fig = plt.figure(figsize=(W / 2.54, H / 2.54))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def box(x, top, w, h, text, gray=False):
    ax.add_patch(FancyBboxPatch((x, top - h), w, h, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=GRAY if gray else "white", ec="black", lw=LINE, zorder=2))
    ax.text(x + w / 2, top - h / 2, text, ha="center", va="center", linespacing=1.18, zorder=3)
    return dict(l=x, r=x + w, t=top, b=top - h, cx=x + w / 2, cy=top - h / 2)


def arrow(p, q, dashed=False):
    ax.annotate("", xy=q, xytext=p, zorder=1,
                arrowprops=dict(arrowstyle="-|>", lw=LINE, color="black", shrinkA=0, shrinkB=0,
                                linestyle=(0, (4, 3)) if dashed else "-", mutation_scale=14))


def band(top, bottom, label):
    ax.add_patch(Rectangle((0.25, bottom), 14.35, top - bottom, fc="none", ec="black",
                           lw=1.0, ls=(0, (5, 3)), zorder=0))
    ax.text(0.5, top - 0.12, label, ha="left", va="top", fontweight="bold")


LABEL_H = 0.95                       # chiều cao dành cho tiêu đề mỗi khối

# ---------------- A. Chuẩn bị dữ liệu ----------------
a_top = H - 0.3
y = a_top - LABEL_H
r1 = box(X0, y, X1 - X0, 1.4, "Kho 3.927 thủ tục (dichvucong.gov.vn),\ntách bước và nhánh")
y = r1["b"] - GAP
r2 = box(XL, y, COL_W, 2.2, "Sinh nhãn bạc: bước,\nnhánh, trích dẫn nguồn\n(NotebookLM hoặc LLM)")
r3 = box(XL, r2["b"] - GAP, COL_W, 1.6, "Sinh câu hỏi theo từng\nbước, lọc vòng đi-vòng-về")
gold = box(XR, y, COL_W, r2["t"] - r3["b"],             # cao đúng bằng hai ô bên trái
           "Bộ test vàng do người\nlàm: gán tay lại\n200–300 mẫu (hai người,\nhệ số kappa) và\n50–150 câu hỏi do\nngười viết", gray=True)
r4 = box(X0, r3["b"] - GAP, X1 - X0, 1.4, "Chia theo thủ tục: train / dev;\nloại thủ tục có trong bộ eval")
a_bot = r4["b"] - 0.2
band(a_top, a_bot, "A. Chuẩn bị dữ liệu")

arrow((r2["cx"], r1["b"]), (r2["cx"], r2["t"]))
arrow((r2["cx"], r2["b"]), (r3["cx"], r3["t"]))
arrow((r3["cx"], r3["b"]), (r3["cx"], r4["t"]))
arrow((r2["r"], r2["cy"]), (gold["l"], r2["cy"]), dashed=True)   # gán tay lại một mẫu nhãn bạc

# ---------------- B. Fine-tune ----------------
b_top = a_bot - 0.35
y = b_top - LABEL_H
b1 = box(X0, y, X1 - X0, 1.4, "Mẫu huấn luyện kiểu RAFT: thủ tục đúng,\nthẻ nhiễu gần nhất, xáo thứ tự ứng viên")
y = b1["b"] - GAP - 0.1
b2 = box(XL, y, COL_W, 2.95, "Tầng 1: truy hồi lai\nBM25 + BGE-M3,\nreranker (LoRA),\ntừ chối theo\nchênh điểm")
b3 = box(XR, y, COL_W, 2.95, "Tầng 2: Qwen3-4B\nQLoRA chọn nhánh, bước,\nbước kế hoặc hỏi lại /\ntừ chối (đầu ra JSON)")
b_bot = b2["b"] - 0.2
band(b_top, b_bot, "B. Fine-tune")

arrow((r4["cx"], r4["b"]), (b1["cx"], b1["t"]))
arrow((b1["cx"] - 3.2, b1["b"]), (b2["cx"], b2["t"]))
arrow((b1["cx"] + 3.2, b1["b"]), (b3["cx"], b3["t"]))
arrow((b2["r"], b2["cy"]), (b3["l"], b3["cy"]))

# ---------------- C. Đánh giá ----------------
c_top = b_bot - 0.35
y = c_top - LABEL_H
c1 = box(X0, y, X1 - X0, 1.4, "Chạy hệ thống và ba baseline (BM25, vị trí,\nTF-IDF) trên bộ test vàng")
y = c1["b"] - GAP - 0.1
c2 = box(XL, y, COL_W, 2.2, "Tầng 1: Recall@1,\nRecall@10, MRR")
c3 = box(XR, y, COL_W, 2.2, "Tầng 2: đúng bước,\nbước kế, lệch ±1,\nF1 hỏi lại / từ chối")
c4 = box(X0, c2["b"] - GAP, X1 - X0, 1.4, "Khoảng tin cậy bootstrap\ntheo thủ tục")
c_bot = c4["b"] - 0.2
band(c_top, c_bot, "C. Đánh giá")

arrow((b2["cx"], b2["b"]), (b2["cx"], c1["t"]))
arrow((b3["cx"], b3["b"]), (b3["cx"], c1["t"]))
arrow((c1["cx"] - 3.2, c1["b"]), (c2["cx"], c2["t"]))
arrow((c1["cx"] + 3.2, c1["b"]), (c3["cx"], c3["t"]))
arrow((c2["cx"], c2["b"]), (c2["cx"], c4["t"]))
arrow((c3["cx"], c3["b"]), (c3["cx"], c4["t"]))

# bộ test vàng đi vòng bên phải sang phần đánh giá
ax.plot([gold["r"], BUS_X, BUS_X], [gold["cy"], gold["cy"], c1["cy"]],
        color="black", lw=LINE, marker="None", zorder=1)
arrow((BUS_X, c1["cy"]), (c1["r"], c1["cy"]))

# cắt đúng nội dung, giữ nguyên tỷ lệ cm (trục chiếm toàn khung)
ax.set_ylim(c_bot - 0.1, a_top + 0.1)
fig.set_size_inches(W / 2.54, (a_top - c_bot + 0.2) / 2.54)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / "luong_thuc_hien.png", dpi=300, pad_inches=0.0, facecolor="white")
fig.savefig(OUT / "luong_thuc_hien.pdf", pad_inches=0.0, facecolor="white")
print("Đã ghi", OUT / "luong_thuc_hien.png", f"({W:.1f} x {a_top - c_bot + 0.2:.1f} cm)")
