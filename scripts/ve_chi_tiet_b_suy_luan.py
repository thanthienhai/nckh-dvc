"""Hình giảng dạy B (chi tiết): một câu hỏi đi qua hai tầng + mẫu huấn luyện tương ứng.

Ví dụ thật: thủ tục 1.014040. Câu hỏi là câu minh họa tự đặt; điểm xếp hạng chỉ minh họa, chưa đo.

Chạy: python -I -X utf8 scripts/ve_chi_tiet_b_suy_luan.py
Ra   : docs/hinh/chi_tiet_b_suy_luan.png (300 dpi, 2834 x 1594 px) và .pdf
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hinh_lib as L  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

L.new()
ax = L.ax
S, SM = 9.0, 8.5            # cỡ chữ thân / chữ nhỏ (pt)
MONO = L.MONO
PITCH = 1.2                # hệ số cách dòng khi tự vẽ từng dòng


def pitch(size):
    return size * PITCH / 72 * 2.54


def wrap(text, width, size, first_w=None, w="normal", family=None):
    """Ngắt dòng tham lam; dòng đầu có thể hẹp hơn (chừa chỗ cho mã đứng trước)."""
    lines, cur = [], ""
    lim = first_w if first_w is not None else width
    for word in text.split(" "):
        cand = f"{cur} {word}".strip()
        if cur and L._width_cm(cand, size, w, family) > lim:
            lines.append(cur)
            cur, lim = word, width
        else:
            cur = cand
    lines.append(cur)
    return lines


def flow(x, ytop, width, text, size=S, prefix=None, st="normal", family=None, w="normal", color=L.INK):
    """Vẽ từng dòng, dòng đầu có thể có 'prefix' in đậm đứng trước. Trả về y đáy."""
    pw = 0.0
    if prefix:
        pw = L._width_cm(prefix, size, "bold", None) + 0.15
    lines = wrap(text, width, size, width - pw, w, family)
    p = pitch(size)
    for i, ln in enumerate(lines):
        yc = ytop - p * (i + 0.5)
        if i == 0 and prefix:
            L.txt(x, yc, prefix, size=size, w="bold", ha="left")
            L.txt(x + pw, yc, ln, size=size, ha="left", st=st, family=family, w=w, color=color)
        else:
            L.txt(x, yc, ln, size=size, ha="left", st=st, family=family, w=w, color=color)
    return ytop - p * len(lines), len(lines)


def lines_h(text, width, size, prefix=None):
    pw = (L._width_cm(prefix, size, "bold", None) + 0.15) if prefix else 0
    return len(wrap(text, width, size, width - pw)) * pitch(size)


def tab(x, y, s, w=0.85, h=0.28, fc=L.GOLD, size=SM):
    """Nhãn nhỏ (LoRA, chip trên mép khối)."""
    L.rbox(x, y, w, h, fc, lw=0.9, r=0.06, z=7)
    L.txt(x + w / 2, y + h / 2 - 0.01, s, size=size, z=8)


def chip(cx, cy, s, w, fc="white", h=0.34, ls="-"):
    L.pill(cx, cy, w, h, s, fc=fc, size=SM, ls=ls)
    # đưa lên trên cùng để đè mép khối
    ax.patches[-1].set_zorder(9)
    ax.texts[-1].set_zorder(10)


# ============================ tiêu đề ============================
L.txt(0.3, 13.15, "B. Hệ thống chạy thế nào: một câu hỏi đi qua hai tầng (ví dụ thật: thủ tục 1.014040)",
      size=13, w="bold", ha="left")

Y0, Y1 = 5.0, 12.85          # đáy / đỉnh nửa trên
HP = Y1 - Y0
X1, W1 = 0.2, 3.1
X2, W2 = 3.75, 7.65
X3, W3 = 11.85, 7.2
X4, W4 = 19.5, 4.2
BLUE_T, GREEN_T, ORANGE_T, PURPLE_T = L.TINT["A"], L.TINT["B"], L.TINT["C"], "#EEE9F6"

# mũi tên giữa 4 khối
for xa, xb in ((X1 + W1, X2), (X2 + W2, X3), (X3 + W3, X4)):
    L.arrow((xa + 0.02, 9.6), (xb - 0.02, 9.6), lw=1.6, z=5)

# ============================ (1) Câu hỏi ============================
L.panel(X1, Y0, W1, HP, "1. Câu hỏi", BLUE_T, size=11)
q = ("Tôi muốn xin giấy phép cho xe tải xử lý sự cố ở Đà Nẵng. "
     "Sở báo hồ sơ còn thiếu giấy, giờ tôi ở bước nào?")
L.bubble(0.4, 8.6, 2.7, 3.35, "", fc="white")
flow(0.55, 11.85, 2.4, q, size=9.5)
L.person(0.95, 7.95)
L.txt(1.6, 8.0, "người dân", size=S, ha="left", st="italic")
L.pill(1.75, 6.95, 2.7, 0.42, "ý định: tìm thủ tục", fc="white", size=S)
L.rbox(0.4, 5.8, 2.7, 0.85, "white", r=0.2)
L.txt(1.75, 6.225, "tình trạng: bị yêu\ncầu bổ sung", size=S)
L.txt(1.75, 5.4, "câu minh họa tự đặt", size=SM, st="italic")

# ============================ (2) Tầng 1 ============================
L.panel(X2, Y0, W2, HP, "2. Tầng 1: chọn thủ tục", GREEN_T, size=11)
cx0 = X2 + 0.25
CWD = W2 - 0.5
L.rbox(cx0, 11.72, 1.3, 0.35, L.GREEN, r=0.1)
L.txt(cx0 + 0.65, 11.895, "BM25", size=S)
L.rbox(cx0, 11.3, 1.3, 0.35, L.GREEN, r=0.1)
L.txt(cx0 + 0.65, 11.475, "BGE-M3", size=S)
mx = cx0 + 1.75
L.rbox(mx, 11.3, 1.3, 0.77, "white", r=0.12)
L.txt(mx + 0.65, 11.685, "hợp nhất", size=S)
rx = mx + 1.75
L.rbox(rx, 11.3, 1.9, 0.77, L.GREEN, r=0.12)
L.txt(rx + 0.95, 11.685, "reranker\n(LoRA)", size=S)
L.arrow((cx0 + 1.3, 11.895), (mx, 11.85))
L.arrow((cx0 + 1.3, 11.475), (mx, 11.55))
L.arrow((mx + 1.3, 11.685), (rx, 11.685))
L.arrow((rx + 0.95, 11.3), (rx + 0.95, 10.98))
L.txt(rx + 1.15, 11.14, "ứng viên (3 thẻ)", size=SM, ha="left", st="italic")

cards = [
    ("1.014040", "Cấp Giấy phép cho phương tiện vận tải phục vụ giải quyết sự cố"),
    ("1.014038", "Cấp Giấy phép cho phương tiện vận tải ra vào thành phố Đà Nẵng (giờ cao điểm)"),
    ("1.014029", "Cấp Giấy phép cho phương tiện vận tải vào đường cấm; dừng, đỗ xe tại khu vực cấm"),
]
cy_top = 10.95
CH, CG = 0.86, 0.07
for i, (code, name) in enumerate(cards):
    y = cy_top - CH - i * (CH + CG)
    top1 = i == 0
    L.rbox(cx0, y, CWD, CH, "white", lw=2.6 if top1 else 1.0, r=0.12, z=3)
    L.dot(cx0 + 0.32, y + CH / 2, i + 1, r=0.2, fc=L.GOLD if top1 else "white", bold=top1)
    flow(cx0 + 0.72, y + CH - 0.07, CWD - 0.9, name, size=SM, prefix=code)
    if top1:
        L.mark(cx0 + CWD, y + CH, "check", r=0.2)
yb = cy_top - 3 * CH - 2 * CG          # đáy thẻ 3

# bộ quyết định
ty = yb - 0.26
L.txt(cx0, ty, "Bộ quyết định theo chênh điểm hạng 1 và hạng 2", size=S, w="bold", ha="left")
L.txt(cx0, ty - 0.31, "điểm chỉ minh họa, chưa đo trên hệ thống này", size=SM, ha="left", st="italic")
base = 5.72
bx1, bx2, bw = cx0 + 0.02, cx0 + 0.92, 0.45
h1, h2 = 1.3, 0.55
ax.add_patch(Rectangle((bx1, base), bw, h1, fc=L.GOLD, ec=L.INK, lw=1.0, zorder=3))
ax.add_patch(Rectangle((bx2, base), bw, h2, fc=L.LGRAY, ec=L.INK, lw=1.0, zorder=3))
L.line([cx0 - 0.05, bx2 + bw + 0.1], [base, base], lw=1.0, z=4)
L.line([bx1 + bw, bx2 + bw + 0.2], [base + h1, base + h1], dashed=True, lw=0.9)
ax_x = bx2 + bw + 0.12
L.arrow((ax_x, base + h2 + 0.3), (ax_x, base + h2 + 0.01), lw=0.9)
L.arrow((ax_x, base + h1 - 0.3), (ax_x, base + h1 - 0.01), lw=0.9)
L.txt(ax_x + 0.3, base + (h1 + h2) / 2, "chênh", size=SM).set_rotation(90)
L.txt(bx1 + bw / 2, base - 0.22, "hạng 1", size=SM)
L.txt(bx2 + bw / 2, base - 0.22, "hạng 2", size=SM)
fx = cx0 + 2.1
RES_R = cx0 + CWD
rows = [
    (7.06, "chênh lớn", "chọn hạng 1\n(đi tiếp tầng 2)", L.BLUE),
    (6.34, "chênh nhỏ\n(thủ tục anh em)", "hỏi lại\nngười dân", L.GOLD),
    (5.62, "không ứng viên\nđủ điểm", "từ chối", L.RED),
]
L.line([fx, fx], [rows[0][0], rows[-1][0]], lw=1.0, z=2)
L.line([ax_x + 0.55, fx], [base + 0.75, base + 0.75], lw=1.0, z=2)
for cy, cond, res, col in rows:
    L.arrow((fx, cy), (fx + 0.3, cy), lw=1.0)
    L.txt(fx + 0.4, cy, cond, size=S, ha="left")
    L.rbox(RES_R - 2.1, cy - 0.34, 2.1, 0.68, col, r=0.3)
    L.txt(RES_R - 1.05, cy, res, size=SM)
    L.arrow((fx + 2.7, cy), (RES_R - 2.1 - 0.02, cy), lw=1.0)

# ============================ (3) Tầng 2 ============================
L.panel(X3, Y0, W3, HP, "3. Tầng 2: chọn bước", ORANGE_T, size=11)
L.txt(X3 + 0.3, 12.0, "ngữ cảnh đưa vào mô hình", size=S, w="bold", ha="left", st="italic")
steps = [
    "Nộp hồ sơ trực tiếp tại Trung tâm phục vụ hành chính công Đà Nẵng hoặc trực tuyến",
    "Sở Xây dựng kiểm tra hồ sơ, yêu cầu bổ sung nếu chưa hợp lệ",
    "Sở Xây dựng thẩm định (đạt thì giải quyết; không đạt thì phiếu hướng dẫn bổ sung)",
    "Trả kết quả",
]
cxl, cw = X3 + 0.25, W3 - 0.5
tw = cw - 0.95
heights = [lines_h(s, tw, SM) + 0.14 for s in steps]
card_top = 11.75
card_h = 0.42 + sum(heights) + 0.06 * 3 + 0.12
L.rbox(cxl, card_top - card_h, cw, card_h, "white", r=0.15, z=3)
L.doc(cxl + 0.12, card_top - 0.37, 0.28, 0.32, lines=2, lw=0.8)
L.txt(cxl + 0.55, card_top - 0.21, "Bản ghi thủ tục 1.014040", size=S, w="bold", ha="left")
y = card_top - 0.42
for i, (s, h) in enumerate(zip(steps, heights)):
    hl = i == 1
    L.rbox(cxl + 0.1, y - h, cw - 0.2, h, L.GOLD if hl else "#F6F6F6", lw=1.8 if hl else 0.7, r=0.08, z=4)
    L.dot(cxl + 0.42, y - h / 2, i + 1, r=0.18, fc="white", bold=hl)
    ax.texts[-1].set_zorder(8)
    flow(cxl + 0.8, y - 0.07, tw, s, size=SM)
    y -= h + 0.06
bot = card_top - card_h
L.arrow((X3 + W3 / 2, bot), (X3 + W3 / 2, bot - 0.33))
rt = bot - 0.33 - 0.28                  # đỉnh hàng Qwen/JSON (chừa chỗ cho nhãn LoRA)
rh = 1.25
qx, qw = cxl, 1.75
L.rbox(qx, rt - rh, qw, rh, L.PURPLE, r=0.15)
L.txt(qx + qw / 2, rt - rh / 2, "Qwen3-4B\n+ QLoRA", size=S, w="bold")
tab(qx + 0.15, rt - 0.02, "LoRA", w=0.75, h=0.26)
jx = qx + qw + 0.4
jw = cxl + cw - jx
L.arrow((qx + qw, rt - rh / 2), (jx, rt - rh / 2))
L.rbox(jx, rt - rh, jw, rh, "white", r=0.12, lw=1.2)
json_txt = '{"nhanh": 0, "buoc": 2,\n "buoc_ke": 3,\n "hanh_dong": "tra_loi"}'
L.txt(jx + 0.15, rt - rh / 2, json_txt, size=SM, ha="left", family=MONO)
L.txt(X3 + W3 / 2, rt - rh - 0.28, "hanh_dong còn có: hoi_lai | tu_choi", size=SM, family=MONO)

# ============================ (4) Câu trả lời ============================
L.panel(X4, Y0, W4, HP, "4. Câu trả lời", PURPLE_T, size=11)
ans = ("Hồ sơ của bạn đang ở bước 2: Sở Xây dựng kiểm tra và yêu cầu bổ sung. "
       "Bạn bổ sung giấy tờ theo phiếu hướng dẫn, sau đó sang bước 3: Sở thẩm định hồ sơ. "
       "Thời hạn giải quyết: 1 ngày làm việc.")
aw = W4 - 0.6
n_lines = len(wrap(ans, aw - 0.35, S))
bh = n_lines * pitch(S) + 0.35
btop = 11.95
L.bubble(X4 + 0.3, btop - bh, aw, bh, "", fc="white")
flow(X4 + 0.47, btop - 0.17, aw - 0.35, ans, size=S)
rob_y = btop - bh - 0.75
L.rbox(X4 + 0.35, rob_y - 0.4, 0.8, 0.7, "#B9C7D9", r=0.15, z=3)
L.line([X4 + 0.75, X4 + 0.75], [rob_y + 0.3, rob_y + 0.5], lw=1.0)
ax.add_patch(Circle((X4 + 0.75, rob_y + 0.53), 0.06, fc=L.INK, zorder=4))
for ex in (X4 + 0.6, X4 + 0.9):
    ax.add_patch(Circle((ex, rob_y - 0.02), 0.07, fc="white", ec=L.INK, lw=0.8, zorder=4))
L.txt(X4 + 1.35, rob_y - 0.05, "hệ thống", size=S, ha="left", st="italic")
L.ptext(X4 + 0.3, rob_y - 0.7, "mọi số liệu lấy lại từ bản ghi thủ tục", aw, size=SM, ha="center", st="italic")

# ============================ dải dưới ============================
L.rbox(0.2, 0.1, 23.6, 4.75, "#F2F2F2", r=0.35, z=0)
L.txt(0.5, 4.57, "Mẫu huấn luyện tương ứng (cùng ví dụ thủ tục 1.014040)", size=11, w="bold", ha="left")

# --- trái: mẫu tầng 1
LX, LW, SY, SH = 0.4, 11.5, 0.22, 3.98
L.rbox(LX, SY, LW, SH, GREEN_T, r=0.3, z=1)
L.txt(LX + 0.3, 3.93, "Mẫu tầng 1 (xếp hạng)", size=10, w="bold", ha="left")
L.bubble(LX + 0.15, 0.85, 2.6, 2.8, "", fc="white")
flow(LX + 0.3, 3.55, 2.3, q, size=SM)
L.arrow((LX + 2.8, 2.3), (LX + 3.12, 2.3))
gx = LX + 3.15
cwid, gap = 3.95, 0.2
CHH = 1.0
rowy = [2.42, 1.2]
grid = [
    (0, 0, "1.014038", "ra vào thành phố Đà Nẵng (giờ cao điểm)", "hard"),
    (0, 1, "1.014040", "phục vụ giải quyết sự cố", "pos"),
    (1, 0, None, "một thủ tục bất kỳ từ kho 3.927 thủ tục", "rand"),
    (1, 1, "1.014029", "vào đường cấm; dừng, đỗ xe tại khu vực cấm", "hard"),
]
for r, c, code, name, kind in grid:
    x = gx + c * (cwid + gap)
    y = rowy[r]
    pos = kind == "pos"
    L.rbox(x, y, cwid, CHH, "white", lw=2.6 if pos else 1.0, ls="-" if pos else (0, (4, 3)), r=0.12, z=3)
    flow(x + 0.2, y + CHH - 0.2, cwid - 0.35, name, size=SM, prefix=code)
    L.mark(x + 0.3, y + CHH, "check" if pos else "cross", r=0.2)
    if pos:
        wc, lab, col = 2.6, "dương: thủ tục đúng", L.BLUE
    elif kind == "hard":
        wc, lab, col = 3.0, "âm khó: thủ tục anh em", L.ORANGE
    else:
        wc, lab, col = 2.1, "âm ngẫu nhiên", L.LGRAY
    chip(x + cwid - 0.15 - wc / 2, y + CHH, lab, wc, fc=col)
L.pill(gx + 1.5, 0.68, 2.9, 0.4, "xáo thứ tự ứng viên", fc="white", size=S)
L.ptext(gx + 3.1, 1.02, "lọc âm giả: nếu câu hỏi vẫn đúng với thủ tục anh em thì không dùng làm âm",
        2 * cwid + gap - 3.1, size=SM, st="italic", va="top")

# --- phải: mẫu tầng 2
RX, RW = 12.1, 11.5
L.rbox(RX, SY, RW, SH, ORANGE_T, r=0.3, z=1)
L.txt(RX + 0.3, 3.93, "Mẫu tầng 2 (chọn bước)", size=10, w="bold", ha="left")
ibx, ibw, ibh, iby = RX + 0.25, 5.2, 1.2, 2.5
L.rbox(ibx, iby, ibw, ibh, "white", r=0.12)
L.doc(ibx + 0.25, iby + 0.25, 0.55, 0.7, lines=3, lw=0.8)
L.txt(ibx + 1.05, iby + ibh / 2, "bản ghi thủ tục 1.014040\n+ câu hỏi người dân", size=S, ha="left")
chip(ibx + ibw - 0.8, iby + ibh, "đầu vào", 1.2, fc=L.BLUE)
jx2 = ibx + ibw + 0.5
jw2 = RX + RW - 0.25 - jx2
L.arrow((ibx + ibw, iby + ibh / 2), (jx2, iby + ibh / 2))
L.rbox(jx2, iby, jw2, ibh, "white", r=0.12, lw=1.2)
L.txt(jx2 + 0.25, iby + ibh / 2 - 0.07, json_txt, size=SM, ha="left", family=MONO)
chip(jx2 + jw2 - 1.15, iby + ibh, "nhãn (JSON)", 1.9, fc=L.GOLD)
L.txt(RX + 0.3, 2.2, "Bốn biến thể của mẫu (giá trị hanh_dong ở nhãn):", size=S, w="bold", ha="left", st="italic")
pw3 = 3.55
for i, (s, act) in enumerate([("trả lời bước 2", "tra_loi"), ("hỏi lại", "hoi_lai"), ("từ chối", "tu_choi")]):
    px = RX + 0.25 + pw3 / 2 + i * (pw3 + 0.12)
    L.rbox(px - pw3 / 2, 1.1, pw3, 0.8, "white", r=0.4)
    L.txt(px, 1.65, s, size=S)
    L.txt(px, 1.32, act, size=SM, family=MONO)
L.rbox(RX + 0.25, 0.35, RW - 0.5, 0.5, "white", r=0.25)
L.txt(RX + RW / 2, 0.6, "bỏ thủ tục đúng khỏi ngữ cảnh → từ chối (kiểu RAFT)", size=S)

L.save("chi_tiet_b_suy_luan")
