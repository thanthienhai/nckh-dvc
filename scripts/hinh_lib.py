"""Thư viện vẽ hình minh họa khổ 16:9 (24 x 13,5 cm) dùng chung cho các hình giảng dạy.

Cách dùng:
    import hinh_lib as L
    L.new()                      # tạo khung 24 x 13,5 cm, đơn vị trục = cm, gốc (0,0) ở góc dưới trái
    L.rbox(...); L.ptext(...); L.arrow(...)
    L.save("ten_hinh")           # ghi docs/hinh/ten_hinh.png (300 dpi, đúng 16:9) và .pdf

Quy ước: tọa độ (x, y) tính bằng cm; y tăng lên trên. Mọi hình trong ảnh phải là minh họa hoặc lấy từ
dữ liệu/kết quả có thật; số liệu chưa đo thì ghi "chưa đo", không điền số.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from cycler import cycler
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle

plt.style.use(str(Path.home() / ".claude/skills/sci-figure/bao_cao.mplstyle"))
plt.rcParams.update({"font.size": 10, "savefig.bbox": "standard", "savefig.pad_inches": 0.0,
                     "axes.prop_cycle": cycler(color=["#1a1a1a"]), "lines.linestyle": "-"})
OUT = Path(__file__).resolve().parent.parent / "docs/hinh"
MONO = "DejaVu Sans Mono"            # chỉ dùng cho đoạn JSON/mã; viết không dấu để chắc chắn hiển thị

INK = "#1a1a1a"
TINT = {"A": "#E6EEF8", "B": "#E7F3E4", "C": "#FBEFDD"}
BLUE, GREEN, ORANGE, PURPLE, GOLD, GRAY, LGRAY, RED = (
    "#BCD2EE", "#BFE0B8", "#F4CF9A", "#DCD3EE", "#F2D675", "#DADADA", "#EEEEEE", "#E9B4B0")

fig = ax = None
W = H = 0.0


def new(w=24.0, h=13.5):
    """Tạo khung vẽ w x h cm."""
    global fig, ax, W, H
    W, H = w, h
    fig = plt.figure(figsize=(w / 2.54, h / 2.54))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def save(name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=300, facecolor="white")
    fig.savefig(OUT / f"{name}.pdf", facecolor="white")
    print("Đã ghi", OUT / f"{name}.png")


# ---------------- chữ ----------------
def txt(x, y, s, size=10, w="normal", ha="center", va="center", st="normal", z=6, family=None, color=INK):
    kw = {"family": family} if family else {}
    return ax.text(x, y, s, fontsize=size, fontweight=w, ha=ha, va=va, fontstyle=st, linespacing=1.15,
                   zorder=z, color=color, **kw)


def _width_cm(s, size, weight, family):
    kw = {"family": family} if family else {}
    t = ax.text(0, 0, s, fontsize=size, fontweight=weight, **kw)
    bb = t.get_window_extent(fig.canvas.get_renderer())
    t.remove()
    return bb.width / fig.dpi * 2.54


def fit(s, width_cm, size=10, w="normal", family=None):
    """Ngắt dòng tham lam sao cho mỗi dòng không rộng quá width_cm. Giữ các \\n có sẵn."""
    out = []
    for para in s.split("\n"):
        line = ""
        for word in para.split(" "):
            cand = f"{line} {word}".strip()
            if line and _width_cm(cand, size, w, family) > width_cm:
                out.append(line)
                line = word
            else:
                line = cand
        out.append(line)
    return "\n".join(out)


def ptext(x, y, s, width, size=10, w="normal", ha="left", va="top", st="normal", family=None, z=6, color=INK):
    """Chữ tự ngắt dòng trong bề rộng width cm. Trả về (số dòng, chiều cao cm ước lượng)."""
    wrapped = fit(s, width, size, w, family)
    n = wrapped.count("\n") + 1
    xx = x if ha == "left" else (x + width / 2 if ha == "center" else x + width)
    txt(xx, y, wrapped, size=size, w=w, ha=ha, va=va, st=st, family=family, z=z, color=color)
    return n, n * size * 1.15 / 72 * 2.54


# ---------- khung, mũi tên ----------
def rbox(x, y, w, h, fc="white", lw=1.0, r=0.15, ls="-", z=3, ec=INK):
    """Hộp bo góc; (x, y) là góc dưới trái."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, ls=ls, zorder=z))


def arrow(p, q, dashed=False, lw=1.1, z=2):
    ax.annotate("", xy=q, xytext=p, zorder=z,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=INK, shrinkA=0, shrinkB=0, mutation_scale=12,
                                linestyle=(0, (4, 3)) if dashed else "-"))


def line(xs, ys, lw=1.0, dashed=False, z=2, color=INK):
    ax.plot(xs, ys, color=color, lw=lw, zorder=z, marker="None", ls=(0, (4, 3)) if dashed else "-")


def elbow(p, q, ymid, dashed=False):
    """Đường gấp khúc p -> (p.x, ymid) -> (q.x, ymid) rồi mũi tên xuống q."""
    line([p[0], p[0], q[0]], [p[1], ymid, ymid], dashed=dashed)
    arrow((q[0], ymid), q, dashed)


# ---------- biểu tượng ----------
def cyl(cx, cy, w, h, fc=BLUE, ry=0.2):
    """Hình trụ cơ sở dữ liệu."""
    ax.add_patch(Ellipse((cx, cy - h / 2 + ry), w, 2 * ry, fc=fc, ec=INK, lw=1.0, zorder=2))
    ax.add_patch(Rectangle((cx - w / 2, cy - h / 2 + ry), w, h - 2 * ry, fc=fc, ec="none", zorder=2))
    for sx in (cx - w / 2, cx + w / 2):
        line([sx, sx], [cy - h / 2 + ry, cy + h / 2 - ry], z=3)
    ax.add_patch(Ellipse((cx, cy + h / 2 - ry), w, 2 * ry, fc=fc, ec=INK, lw=1.0, zorder=4))


def mark(cx, cy, kind, r=0.2):
    """Dấu tick ('check') hoặc gạch chéo ('cross') trong vòng tròn."""
    ax.add_patch(Circle((cx, cy), r, fc="white", ec=INK, lw=1.0, zorder=7))
    k = r * 0.45
    if kind == "check":
        line([cx - k, cx - 0.1 * r, cx + 0.55 * r], [cy, cy - 0.4 * r, cy + 0.45 * r], lw=1.6, z=8)
    else:
        line([cx - k, cx + k], [cy - k, cy + k], lw=1.3, z=8)
        line([cx - k, cx + k], [cy + k, cy - k], lw=1.3, z=8)


def doc(x, y, w, h, fc="white", lines=3, ls="-", lw=1.0, z=3):
    """Trang tài liệu có góc gấp và vài dòng kẻ."""
    f = min(w, h) * 0.28
    ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - f), (x + w - f, y + h), (x, y + h)],
                         closed=True, fc=fc, ec=INK, lw=lw, ls=ls, zorder=z))
    ax.add_patch(Polygon([(x + w - f, y + h), (x + w - f, y + h - f), (x + w, y + h - f)], closed=True,
                         fc=LGRAY, ec=INK, lw=0.8, zorder=z + 1))
    for i in range(lines):
        ly = y + h - f - 0.2 - i * (h - f - 0.3) / max(lines, 1)
        line([x + 0.15, x + w - 0.15], [ly, ly], lw=0.8, z=z + 1, color="#777")


def bubble(x, y, w, h, s="", fc="white", size=9.5, tail=True):
    """Bóng thoại; (x, y) là góc dưới trái của thân bóng. s=\"\" thì không viết chữ."""
    if tail:
        ax.add_patch(Polygon([(x + 0.2, y + 0.02), (x + 0.1, y - 0.25), (x + 0.5, y + 0.02)], closed=True,
                             fc=fc, ec=INK, lw=1.0, zorder=2))
    rbox(x, y, w, h, fc, r=0.2, z=3)
    if s:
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


def warn(cx, cy, s=0.5):
    """Tam giác cảnh báo (dùng cho ô 'rủi ro')."""
    ax.add_patch(Polygon([(cx - s / 2, cy - s * 0.4), (cx + s / 2, cy - s * 0.4), (cx, cy + s * 0.5)], closed=True,
                         fc=GOLD, ec=INK, lw=1.0, zorder=5))
    txt(cx, cy - s * 0.1, "!", size=9, w="bold", z=6)


def dot(cx, cy, n, r=0.25, fc="white", bold=False, lw=1.0):
    """Vòng tròn đánh số."""
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec=INK, lw=lw, zorder=4))
    txt(cx, cy - 0.01, str(n), size=9.5, w="bold" if bold else "normal")


def pill(cx, cy, w, h, s, fc="white", size=9.5, lw=1.0, ls="-"):
    rbox(cx - w / 2, cy - h / 2, w, h, fc, lw=lw, r=h / 2, ls=ls)
    txt(cx, cy, s, size=size)


def chip(cx, cy, kind, w=1.5, h=0.45, size=8.5):
    """Nhãn trạng thái: 'đã đo' (nền đậm), 'chưa đo' (viền nét đứt), 'kế hoạch' (xám)."""
    if kind == "đã đo":
        pill(cx, cy, w, h, kind, fc="#555555", size=size)
        ax.texts[-1].set_color("white")
    elif kind == "chưa đo":
        pill(cx, cy, w, h, kind, fc="white", size=size, ls="--")
    else:
        pill(cx, cy, w, h, kind, fc=GRAY, size=size)


def panel(x, y, w, h, title, tint, size=12):
    """Khối nền bo góc có tiêu đề đậm ở góc trên trái."""
    rbox(x, y, w, h, tint, lw=1.0, r=0.35, z=0)
    txt(x + 0.3, y + h - 0.45, title, size=size, w="bold", ha="left")
