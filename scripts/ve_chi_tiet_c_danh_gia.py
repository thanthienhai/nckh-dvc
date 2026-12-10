"""Hình giảng dạy: C. Đánh giá - các baseline và chỉ số (16:9, 24 x 13,5 cm).

Số đã đo lấy từ docs/research/04_baseline_truy_hoi.md (81 câu eval khớp được kho). Ô "chưa đo" để "–".
Chạy: python -I -X utf8 scripts/ve_chi_tiet_c_danh_gia.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hinh_lib as L  # noqa: E402

BODY = 9.0
LH = BODY * 1.15 / 72 * 2.54          # chiều cao một dòng chữ thân (cm)
HILITE = "#FFF1B8"
PANEL = "#F4F4F4"
LINEC = "#8a8a8a"


def nlines(s, width, size=BODY, w="normal"):
    return L.fit(s, width, size, w).count("\n") + 1


def PT(x, y, s, width, size=BODY, w="normal", st="normal", va="top", ha="left", z=6):
    """Chữ nhiều dòng, mỗi dòng đặt theo đường cơ sở nên các ô cạnh nhau thẳng hàng. Trả về số dòng."""
    wf = width - (0.4 if st == "italic" else 0.0)
    lines = L.fit(s, wf, size, w).split("\n")
    n = len(lines)
    sz = size / 72 * 2.54
    pitch = 1.15 * sz
    top = y + n * pitch / 2 if va == "center" else y
    for i, ln in enumerate(lines):
        L.txt(x, top - i * pitch - 0.85 * sz, ln, size=size, w=w, ha=ha, va="baseline", st=st, z=z)
    return n


# ---------------------------------------------------------------- bảng bên trái
def table(x, ytop, cols, header, rows, hl_last=True, minh=0.46, aligns=None):
    """cols: danh sách bề rộng; rows: mỗi ô là str hoặc ('chip', kind). Trả về y đáy bảng."""
    aligns = aligns or ["l"] * len(cols)
    tw = sum(cols)
    xs = [x]
    for c in cols:
        xs.append(xs[-1] + c)
    pad = 0.12

    def height(row):
        h = minh
        for c, cw in zip(row, cols):
            if isinstance(c, str):
                h = max(h, nlines(c, cw - 2 * pad) * LH + 0.16)
        return h

    hh = 0.44
    hs = [height(r) for r in rows]
    if hl_last:
        hs[-1] = max(hs[-1], 0.56)
    total = hh + sum(hs)
    ybot = ytop - total
    L.rbox(x, ybot, tw, total, "white", lw=1.0, r=0.08, z=1)
    # hàng tiêu đề
    L.rbox(x, ytop - hh, tw, hh, L.GRAY, lw=1.0, r=0.08, z=2)
    L.ax.add_patch(L.Rectangle((x + 0.001, ytop - hh), tw - 0.002, 0.1, fc=L.GRAY, ec="none", zorder=2))
    for i, h in enumerate(header):
        cx = xs[i] + cols[i] / 2 if aligns[i] == "c" else xs[i] + pad
        L.txt(cx, ytop - hh / 2, h, size=BODY, w="bold", ha="center" if aligns[i] == "c" else "left")
    y = ytop - hh
    if hl_last:
        L.rbox(x + 0.04, ybot + 0.04, tw - 0.08, hs[-1] - 0.08, HILITE, lw=2.2, r=0.06, z=2.5)
    for ri, (row, h) in enumerate(zip(rows, hs)):
        last = hl_last and ri == len(rows) - 1
        if ri > 0:
            L.line([x, x + tw], [y, y], lw=0.6, color=LINEC, z=2)
        cy = y - h / 2
        for i, c in enumerate(row):
            if isinstance(c, tuple):
                L.chip(xs[i] + cols[i] / 2, cy, c[1], w=min(1.5, cols[i] - 0.2), h=0.38)
            elif aligns[i] == "c":
                L.txt(xs[i] + cols[i] / 2, cy, c, size=BODY, w="bold" if last else "normal")
            else:
                PT(xs[i] + pad, cy, c, cols[i] - 2 * pad, size=BODY, va="center",
                   w="bold" if (last and i == 0) else "normal")
        y -= h
    for xv in xs[1:-1]:
        L.line([xv, xv], [ytop, ybot + (hs[-1] if hl_last else 0)], lw=0.6, color=LINEC, z=2)
    return ybot


# ---------------------------------------------------------------- khối bên phải
RS = 9.0                                   # cỡ chữ khối phải
RLH = RS * 1.15 / 72 * 2.54


def block(x, ytop, w, build):
    """build(x, y0, w, d) trả về chiều cao nội dung. Đo trước (d=False), rồi vẽ nền + nội dung."""
    h = build(x, ytop, w, False)
    L.rbox(x, ytop - h, w, h, PANEL, lw=1.0, r=0.3, z=0)
    build(x, ytop, w, True)
    return h


def P(x, y, s, width, d, size=RS, w="normal", st="normal", va="top"):
    wf = width - (0.4 if st == "italic" else 0.0)        # chữ nghiêng rộng hơn số đo
    n = nlines(s, wf, size, w)
    if d:
        PT(x, y, s, width, size=size, w=w, st=st, va=va)
    return n * size * 1.15 / 72 * 2.54


def head(x, y0, W, d, title):
    if d:
        L.txt(x + 0.3, y0 - 0.34, title, size=11, w="bold", ha="left")
    return 0.55


def b_chiso(x, y0, W, d):
    y = y0 - head(x, y0, W, d, "Chỉ số")
    strip, tcol = 1.25, 2.25
    dcol = W - 0.4 - 0.15 - strip - tcol - 0.25
    groups = [
        ("Tầng 1", [("Recall@k", "thủ tục đúng nằm trong k hạng đầu"),
                    ("MRR", "trung bình nghịch đảo hạng")]),
        ("Tầng 2", [("Đúng bước", "trùng khớp"),
                    ("Bước kế", "đúng bước tiếp theo"),
                    ("Lệch ±1", "tách lệch sớm / muộn"),
                    ("F1", "của quyết định hỏi lại / từ chối"),
                    ("Khoảng tin cậy", "bootstrap theo thủ tục (không theo câu hỏi)")]),
    ]
    for gname, items in groups:
        hs = [max(nlines(t, tcol, RS, "bold"), nlines(df, dcol, RS)) * RLH + 0.03 for t, df in items]
        gh = sum(hs) + 0.08
        if d:
            L.rbox(x + 0.2, y - gh, W - 0.4, gh, "white", lw=0.8, r=0.15, z=1)
            L.txt(x + 0.2 + 0.15, y - gh / 2, gname, size=RS, w="bold", ha="left", st="italic")
            L.line([x + 0.2 + strip] * 2, [y - 0.08, y - gh + 0.08], lw=0.6, color=LINEC, z=2)
        yy = y - 0.05
        for (t, df), h in zip(items, hs):
            if d:
                PT(x + 0.2 + strip + 0.15, yy, t, tcol, size=RS, w="bold")
                PT(x + 0.2 + strip + 0.15 + tcol + 0.1, yy, df, dcol, size=RS)
            yy -= h
        y -= gh + 0.06
    return (y0 - y) + 0.04


def b_ablation(x, y0, W, d):
    y = y0 - head(x, y0, W, d, "Ablation")
    if d:
        L.chip(x + W - 1.25, y0 - 0.34, "chưa đo", w=1.8, h=0.4)
        L.ax.texts[-1].set_text("chưa chạy")
    items = ["Bỏ thẻ nhiễu kiểu RAFT",
             "Bỏ mẫu hỏi lại / từ chối",
             "Chỉ nhóm có số bước so với cả nhóm gạch đầu dòng",
             "Nhãn bạc chưa lọc so với đã lọc",
             "Ngữ cảnh đầy đủ so với rút gọn"]
    for s in items:
        if d:
            L.txt(x + 0.35, y - 0.3 * 0.318 - 0.45 * 0.318, "•", size=RS, ha="left")
        y -= P(x + 0.65, y, s, W - 0.95, d) + 0.02
    return (y0 - y) + 0.1


QUESTION = "Xe tải chở máy móc muốn xin giấy phép đi vào thành phố giờ cao điểm để xử lý sự cố, làm thế nào?"
RESULTS = [
    (1, "36,11", "1.014038", "Cấp Giấy phép cho phương tiện vận tải ra vào thành phố Đà Nẵng (giờ cao điểm)", "cross"),
    (2, "18,24", "1.014040", "Cấp Giấy phép cho phương tiện vận tải phục vụ giải quyết sự cố", "check"),
    (3, "16,08", "1.014029", "Cấp Giấy phép cho phương tiện vận tải vào đường cấm; dừng, đỗ xe tại khu vực cấm", None),
]


def b_bm25(x, y0, W, d):
    y = y0 - head(x, y0, W, d, "Ví dụ lỗi BM25")
    y -= P(x + 0.3, y, "chạy thật trên tên thủ tục; câu hỏi tự đặt để minh họa", W - 0.6, d,
           size=8.5, st="italic") + 0.06
    qw = W - 0.4 - 0.3
    qs = "Câu hỏi: " + QUESTION
    qh = nlines(qs, qw) * RLH + 0.12
    if d:
        L.rbox(x + 0.2, y - qh, W - 0.4, qh, "white", lw=0.8, r=0.15, z=1)
        PT(x + 0.35, y - 0.06, qs, qw, size=RS)
    y -= qh + 0.08
    lw_ = 1.2
    tw = W - 0.4 - lw_ - 0.2 - 0.7
    for rank, sc, mid, name, mk in RESULTS:
        s = f"{mid}  {name}"
        h = max(nlines(s, tw) * RLH + 0.11, 0.66)
        if d:
            hi = mk == "check"
            L.rbox(x + 0.2, y - h, W - 0.4, h, HILITE if hi else "white", lw=1.8 if hi else 0.8, r=0.15, z=1)
            cx = x + 0.2 + lw_ / 2 + 0.03
            L.txt(cx, y - h / 2 + 0.16, f"hạng {rank}", size=RS, w="bold")
            L.txt(cx, y - h / 2 - 0.16, sc, size=RS)
            L.line([x + 0.2 + lw_ + 0.05] * 2, [y - 0.08, y - h + 0.08], lw=0.6, color=LINEC, z=2)
            PT(x + 0.2 + lw_ + 0.17, y - h / 2, s, tw, size=RS, va="center")
            if mk:
                L.mark(x + W - 0.2 - 0.38, y - h / 2, mk, r=0.2)
        y -= h + 0.05
    if d:
        L.mark(x + 0.43, y - 0.2, "cross", r=0.13)
        L.txt(x + 0.65, y - 0.2, "thủ tục anh em", size=RS, ha="left")
        L.mark(x + 3.5, y - 0.2, "check", r=0.13)
        L.txt(x + 3.72, y - 0.2, "thủ tục đúng theo ý định", size=RS, ha="left")
    y -= 0.42
    y -= P(x + 0.3, y, "Nhận xét: cụm “giờ cao điểm” kéo BM25 về thủ tục anh em, nên cần reranker và âm khó.",
           W - 0.6, d, w="bold") + 0.05
    y -= P(x + 0.3, y, "Tên thủ tục được rút gọn nếu cần.", W - 0.6, d, size=8.5, st="italic")
    return (y0 - y) + 0.12


def main():
    L.new()
    L.txt(0.4, 13.0, "C. Đánh giá: các baseline và chỉ số", size=13, w="bold", ha="left")

    LX, LW = 0.4, 13.5
    RX = LX + LW + 0.3
    RW = 23.6 - RX

    # ---- Bảng 1
    y = 12.55
    L.txt(LX, y - 0.15, "Tầng 1: chọn thủ tục", size=11, w="bold", ha="left")
    L.txt(LX + LW - 5.4, y - 0.15, "Trạng thái:", size=BODY, ha="right")
    for i, k in enumerate(["đã đo", "chưa đo", "kế hoạch"]):
        L.chip(LX + LW - 4.45 + i * 1.75, y - 0.15, k, w=1.55, h=0.4)
    cols1 = [0, 1.9, 1.55, 1.7, 1.35]
    cols1[0] = LW - sum(cols1[1:])
    rows1 = [
        ["BM25, tên thủ tục", ("chip", "đã đo"), "70,4", "91,4", "0,782"],
        ["BM25, tên + lĩnh vực", ("chip", "đã đo"), "70,4", "91,4", "0,787"],
        ["BM25, tên + bước + hồ sơ (uni+bigram)", ("chip", "đã đo"), "51,9", "92,6", "0,655"],
        ["Hợp nhất RRF (tên, nội dung)*", ("chip", "đã đo"), "60,5", "96,3", "0,729"],
        ["BGE-M3 dense, chưa fine-tune", ("chip", "chưa đo"), "–", "–", "–"],
        ["BM25 + BGE-M3 lai", ("chip", "chưa đo"), "–", "–", "–"],
        ["Lai + reranker chưa fine-tune", ("chip", "chưa đo"), "–", "–", "–"],
        ["Hệ thống đề xuất: lai + reranker fine-tune LoRA + từ chối theo chênh điểm",
         ("chip", "kế hoạch"), "–", "–", "–"],
    ]
    yb = table(LX, y - 0.38, cols1, ["Phương pháp", "Trạng thái", "R@1 (%)", "R@10 (%)", "MRR"], rows1,
               aligns=["l", "c", "c", "c", "c"])
    yb -= 0.1
    note1 = ("* chọn sau khi đã thấy kết quả, nên lạc quan. BGE-M3 chưa đo vì Hugging Face chặn tải mô hình. "
             "n = 81; khoảng tin cậy 95% của R@10 rộng khoảng 11–12 điểm, nên chênh nhỏ giữa các dòng chưa kết luận được. "
             "19/100 câu eval trỏ ra ngoài kho.")
    n = PT(LX, yb, note1, LW, size=BODY, st="italic")
    h = n * 1.15 * BODY / 72 * 2.54
    # ---- Bảng 2
    y2 = yb - h - 0.12
    L.txt(LX, y2 - 0.15, "Tầng 2: chọn bước", size=11, w="bold", ha="left")
    cols2 = [6.6, 1.7, 0]
    cols2[2] = LW - cols2[0] - cols2[1]
    rows2 = [
        ["Ngẫu nhiên", ("chip", "kế hoạch"), "ước tính: ≈ 30% nếu thủ tục có ~3,3 bước (trung bình nhóm có số)"],
        ["Luôn bước 1 / bước giữa", ("chip", "chưa đo"), "baseline theo vị trí"],
        ["TF-IDF hoặc BM25 giữa câu hỏi và văn bản từng bước", ("chip", "chưa đo"), "khớp từ khóa"],
        ["Cross-encoder chấm từng bước", ("chip", "chưa đo"), "chưa fine-tune"],
        ["Prompt suông Qwen3-4B, cùng định dạng JSON", ("chip", "chưa đo"), "cùng cỡ mô hình, không fine-tune"],
        ["Prompt suông LLM lớn (qua API)", ("chip", "chưa đo"), "mốc tham chiếu mạnh"],
        ["Hệ thống đề xuất: Qwen3-4B QLoRA", ("chip", "kế hoạch"), "–"],
    ]
    yb2 = table(LX, y2 - 0.38, cols2, ["Phương pháp", "Trạng thái", "Ý nghĩa của baseline"], rows2,
                aligns=["l", "c", "l"])
    print(f"đáy bảng 2: y = {yb2:.2f} cm")

    # ---- Khối phải
    ytop = 13.2
    gap = 0.09
    for fn in (b_chiso, b_ablation, b_bm25):
        h = block(RX, ytop, RW, fn)
        ytop -= h + gap
    print(f"đáy khối phải: y = {ytop + gap:.2f} cm")
    L.save("chi_tiet_c_danh_gia")


if __name__ == "__main__":
    main()
