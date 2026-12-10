"""Hình giảng dạy: chi tiết khối A (chuẩn bị dữ liệu) - một thủ tục đi qua 5 bước.

Chạy: python -I -X utf8 scripts/ve_chi_tiet_a_du_lieu.py
Ghi:  docs/hinh/chi_tiet_a_du_lieu.png (+ .pdf)
Dữ liệu ví dụ: thủ tục 1.014040 (bốn bước rút gọn từ dữ liệu); nhãn JSON, câu hỏi, bảng gán nhãn là minh họa.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hinh_lib as L  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

# ---------------- bố cục ----------------
M, GAP = 0.25, 0.45
CW = (24 - 2 * M - 4 * GAP) / 5          # bề rộng cột
X0 = [M + i * (CW + GAP) for i in range(5)]
PX = 0.14                                # lề chữ trong hộp
TW = CW - 2 * PX - 0.06                  # bề rộng chữ trong hộp
SZ = 8.6
LH = SZ * 1.15 / 72 * 2.54               # cao một dòng chữ thân (cm)
MSZ = 8.5
MLH = MSZ * 1.15 / 72 * 2.54             # cao một dòng mã
T0 = 0.27                                # chừa chỗ cho nhãn nằm trên viền hộp
BP = 0.12                                # đệm đáy hộp
TOP, HEAD, ICON = 12.74, 0.78, 0.68
VG = 0.20                                # khoảng cách dọc giữa các hộp


def nl(s, w, wt="normal", size=SZ, fam=None):
    return L.fit(s, w, size, wt, fam).count("\n") + 1


def sdot(cx, cy, n, r=0.17, fc="white"):
    L.ax.add_patch(Circle((cx, cy), r, fc=fc, ec=L.INK, lw=1.0, zorder=4))
    L.txt(cx, cy - 0.01, str(n), size=8.5, z=6)


def tab(x, yt, s, fc="white"):
    """Nhãn nằm trên viền hộp; trả về bề rộng."""
    w = L._width_cm(s, 9, "bold", None) + 0.3
    h = 0.36
    L.rbox(x, yt - h / 2, w, h, fc, lw=0.9, r=h / 2, z=4)
    L.txt(x + w / 2, yt, s, size=9, w="bold", z=7)
    return w


def box(x0, yt, h, fc="white"):
    L.rbox(x0 + 0.08, yt - h, CW - 0.16, h, fc, lw=1.0, r=0.2, z=3)


# ---------------- biểu tượng đầu cột ----------------
def icon1(x0, y):
    L.cyl(x0 + 0.5, y, 0.6, 0.64)
    L.arrow((x0 + 0.9, y), (x0 + 1.3, y))
    L.doc(x0 + 1.4, y - 0.33, 0.55, 0.66, lines=3)
    L.arrow((x0 + 2.1, y), (x0 + 2.5, y))
    xs = [x0 + 2.78 + 0.45 * i for i in range(4)]
    L.line([xs[0], xs[-1]], [y, y], z=2)
    for i, cx in enumerate(xs, 1):
        sdot(cx, y, i, r=0.16)


def icon2(x0, y):
    L.rbox(x0 + 0.3, y - 0.3, 1.1, 0.56, L.PURPLE, r=0.15)
    L.txt(x0 + 0.85, y - 0.02, "LLM", size=10, w="bold")
    L.sparkle(x0 + 1.4, y + 0.24, 0.16)
    L.arrow((x0 + 1.65, y), (x0 + 2.2, y))
    xl, xr = x0 + 2.35, x0 + CW - 0.3
    L.ax.add_patch(Polygon([(xl + 0.25, y + 0.3), (xr, y + 0.3), (xr, y - 0.3), (xl + 0.25, y - 0.3), (xl, y)],
                           closed=True, fc=L.GRAY, ec=L.INK, lw=1.0, zorder=3))
    L.ax.add_patch(Circle((xl + 0.25, y), 0.05, fc="white", ec=L.INK, lw=0.8, zorder=4))
    L.txt((xl + xr) / 2 + 0.15, y, "nhãn", size=9.5)


def icon3(x0, y):
    for i, (dx, fc) in enumerate([(0.25, "white"), (1.25, L.TINT["A"]), (2.25, "white"), (3.15, L.TINT["A"])]):
        L.bubble(x0 + dx, y - 0.07, 0.85, 0.42, "?", fc=fc, size=10)


def icon4(x0, y):
    L.funnel(x0 + 0.7, y, 0.85, 0.66)
    L.arrow((x0 + 1.4, y), (x0 + 1.8, y))
    xb, wb = x0 + 1.95, 2.1
    L.ax.add_patch(Rectangle((xb, y - 0.2), wb * 0.78, 0.4, fc="white", ec=L.INK, lw=1.0, hatch="..", zorder=3))
    L.ax.add_patch(Rectangle((xb + wb * 0.78, y - 0.2), wb * 0.13, 0.4, fc=L.LGRAY, ec=L.INK, lw=1.0, zorder=3))
    L.ax.add_patch(Rectangle((xb + wb * 0.91, y - 0.2), wb * 0.09, 0.4, fc=L.LGRAY, ec=L.INK, lw=1.0, hatch="////", zorder=3))


def icon5(x0, y):
    L.person(x0 + 0.6, y, 0.6)
    L.person(x0 + 1.15, y, 0.6)
    L.arrow((x0 + 1.7, y), (x0 + 2.3, y))
    L.star(x0 + 3.0, y, 0.36)
    L.mark(x0 + 3.45, y + 0.2, "check", r=0.13)


# ---------------- ô "Ví dụ": mỗi hàm trả về chiều cao dùng; off = dịch xuống để canh giữa ----------------
def ex1(x0, yt, off=0.0):
    x = x0 + PX
    y = yt - T0 - off
    steps = ["Nộp hồ sơ trực tiếp tại Trung tâm phục vụ hành chính công Đà Nẵng hoặc trực tuyến.",
             "Sở Xây dựng tiếp nhận, kiểm tra hồ sơ; yêu cầu bổ sung nếu chưa hợp lệ.",
             "Sở Xây dựng thẩm định: a) đạt thì giải quyết; b) không đạt thì có phiếu hướng dẫn bổ sung.",
             "Trả kết quả cho tổ chức, công dân."]
    for i, s in enumerate(steps, 1):
        n = nl(s, TW - 0.45)
        sdot(x + 0.2, y - LH / 2, i)
        L.ptext(x + 0.45, y, s, TW - 0.45, size=SZ)
        y -= max(n * LH, 0.36) + 0.12
    n, _ = L.ptext(x, y, "Chú ý: bước 3 còn nhánh a/b bên trong.", TW, size=SZ, st="italic")
    y -= n * LH
    return (yt - T0 - y) + BP - off


def ex2(x0, yt, off=0.0):
    x = x0 + PX
    y = yt - T0 - off
    n, _ = L.ptext(x, y, "Nhãn cho bước 2 (xuống dòng chỉ để vừa khung):", TW, size=SZ)
    y -= n * LH + 0.1
    code = ['{"buoc": 2,', '"ai_lam": "co quan",', '"viec": "kiem tra,', ' yeu cau bo sung",',
            '"trich_dan": "So Xay', ' dung tiep nhan ho', ' so..."}']
    hb = len(code) * MLH + 0.2
    L.rbox(x, y - hb, TW, hb, "#F2F2F2", lw=0.8, r=0.1, z=3)
    L.txt(x + 0.1, y - 0.1, "\n".join(code), size=MSZ, ha="left", va="top", family=L.MONO)
    y -= hb + 0.14
    n, _ = L.ptext(x, y, "NotebookLM hoặc LLM đọc bản ghi, trả nhãn kèm trích dẫn.", TW, size=SZ)
    y -= n * LH
    return (yt - T0 - y) + BP - off


def ex3(x0, yt, off=0.0):
    x = x0 + 0.19
    bw = CW - 0.38
    tw = bw - 0.12
    y = yt - 0.38 - off                      # mép trên bóng thoại đầu tiên
    items = [("what_is", "Xin phép cho xe tải xử lý sự cố ở Đà Nẵng là thủ tục gì?", "→ thủ tục"),
             ("current_step", "Sở báo hồ sơ của tôi còn thiếu giấy, giờ tôi ở bước nào?", "→ bước 2, kế tiếp bước 3"),
             ("clarify", "Tôi muốn xin giấy phép cho xe vận tải",
              "→ hỏi lại (3 thủ tục tương tự: 1.014040, 1.014038, 1.014029)"),
             ("abstain", "Giá vé máy bay đi Đà Nẵng?", "→ từ chối")]
    for tag, q, a in items:
        nq, na = nl(q, tw), nl(a, tw, "normal")
        hb = 0.2 + (nq + na) * LH + 0.13
        L.ax.add_patch(Polygon([(x + 0.02, y - hb + 0.3), (x - 0.11, y - hb + 0.1), (x + 0.02, y - hb + 0.12)],
                               closed=True, fc=L.TINT["A"], ec=L.INK, lw=1.0, zorder=2))
        L.rbox(x, y - hb, bw, hb, L.TINT["A"], lw=1.0, r=0.2, z=3)
        L.ptext(x + 0.06, y - 0.2, q, tw, size=SZ)
        L.ptext(x + 0.06, y - 0.2 - nq * LH, a, tw, size=SZ, st="italic")
        tag_s = f"[{tag}]"
        pw = L._width_cm(tag_s, MSZ, "normal", L.MONO) + 0.24
        L.rbox(x + bw - pw - 0.15, y - 0.17, pw, 0.34, "white", lw=0.9, r=0.17, z=4)
        L.txt(x + bw - 0.15 - pw / 2, y, tag_s, size=MSZ, family=L.MONO, z=7)
        y -= hb + 0.17
    return (yt - (y + 0.17)) + BP - off


def ex4(x0, yt, off=0.0):
    x = x0 + PX
    y = yt - T0 - off
    items = [("check", "mô hình khác họ trả lại đúng bước (vòng đi-vòng-về)"),
             ("check", "hai nguồn nhãn đồng ý"),
             ("check", "số tiền, số ngày, mã thủ tục có trong bản ghi"),
             ("cross", "loại câu chép nguyên cụm từ của bước")]
    for kind, s in items:
        n = nl(s, TW - 0.5)
        L.mark(x + 0.2, y - LH / 2 + 0.01, kind, r=0.16)
        L.ptext(x + 0.48, y, s, TW - 0.5, size=SZ)
        y -= max(n * LH, 0.34) + 0.1
    y -= 0.08
    n, _ = L.ptext(x, y, "Chia theo thủ tục (tỷ lệ thật):", TW, size=SZ, w="bold")
    y -= n * LH + 0.12
    tot, tr, dv, ev = 3927, 3662, 184, 81
    xb, bw = x + 0.05, TW - 0.1
    wt, wd, we = bw * tr / tot, bw * dv / tot, bw * ev / tot
    bh = 0.34
    L.ax.add_patch(Rectangle((xb, y - bh), wt, bh, fc="white", ec=L.INK, lw=1.0, hatch="..", zorder=3))
    L.ax.add_patch(Rectangle((xb + wt, y - bh), wd, bh, fc=L.LGRAY, ec=L.INK, lw=1.0, zorder=3))
    L.ax.add_patch(Rectangle((xb + wt + wd, y - bh), we, bh, fc=L.LGRAY, ec=L.INK, lw=1.0, hatch="////", zorder=3))
    t = L.txt(xb + wt / 2, y - bh / 2, "train 3.662", size=SZ, w="bold")
    t.set_bbox(dict(fc="white", ec="none", pad=1.5))
    xd, xe = xb + wt + wd / 2, xb + wt + wd + we / 2
    L.line([xd, xd], [y - bh, y - bh - 0.3], lw=0.9, z=6)
    L.txt(xd - 0.07, y - bh - 0.38, "dev 184", size=SZ, ha="right")
    L.line([xe, xe], [y - bh, y - bh - 0.68], lw=0.9, z=6)
    L.txt(xe - 0.07, y - bh - 0.76, "eval giữ lại 81", size=SZ, ha="right")
    y -= bh + 0.98
    n, _ = L.ptext(x, y, "(đếm theo 100 câu eval xem trước)", TW, size=SZ, st="italic")
    y -= n * LH
    return (yt - T0 - y) + BP - off


def ex5(x0, yt, off=0.0):
    x = x0 + PX
    y = yt - T0 - off
    c0 = 0.7
    c3 = 1.1
    cmid = (TW - c0 - c3) / 2
    cw = [c0, cmid, cmid, c3]
    xs = [x]
    for w in cw:
        xs.append(xs[-1] + w)
    # hàng đầu: hai người gán nhãn A, B
    for j, lab in ((1, "A"), (2, "B")):
        L.person(xs[j] + cw[j] / 2 - 0.17, y - 0.3, 0.5)
        L.txt(xs[j] + cw[j] / 2 + 0.2, y - 0.3, lab, size=SZ, w="bold")
    L.txt(xs[3] + cw[3] / 2, y - 0.3, "kết quả", size=SZ, w="bold")
    y -= 0.6
    rows = [("câu 1", "bước 2", "bước 2", "đồng ý"),
            ("câu 2", "bước 2", "bước 3", "lệch 1")]
    rh = 0.56
    for r in rows:
        for j, t in enumerate(r):
            L.ax.add_patch(Rectangle((xs[j], y - rh), cw[j], rh, fc="white" if j else L.LGRAY, ec=L.INK, lw=0.8,
                                     zorder=3))
            L.txt(xs[j] + cw[j] / 2, y - rh / 2, t, size=SZ)
        y -= rh
    y -= 0.14
    L.mark(x + 0.16, y - LH / 2, "check", r=0.14)
    L.ptext(x + 0.42, y, "câu 1: hai người đồng ý.", TW - 0.42, size=SZ)
    y -= LH + 0.1
    L.warn(x + 0.16, y - LH / 2, 0.36)
    n, _ = L.ptext(x + 0.42, y, "câu 2: lệch 1 bước: họp và chốt quy ước.", TW - 0.42, size=SZ)
    y -= max(n * LH, 0.36) + 0.14
    t = "Hệ số kappa (κ):"
    L.txt(x, y - 0.2, t, size=SZ, ha="left")
    L.chip(x + L._width_cm(t, SZ, "normal", None) + 0.75, y - 0.2, "chưa đo", w=1.3, h=0.4)
    y -= 0.4
    return (yt - T0 - y) + BP - off


EX = [ex1, ex2, ex3, ex4, ex5]
WHY = ["Văn bản thô là một khối chữ; mô hình cần danh sách bước có số để chọn.",
       "Nhãn có trích dẫn nên kiểm được, tốt hơn quy tắc regex.",
       "Mỗi loại dạy mô hình một hành vi: trả lời, định vị bước, hỏi lại, từ chối.",
       "Chia theo thủ tục để một thủ tục không nằm ở cả train và test.",
       "Test không lấy nhãn từ máy, nên đo được mô hình hiểu thật hay chỉ học lại bộ tách."]
RISK = ["Chỉ 49% thủ tục có “Bước N” gốc (1.916); 42% gạch đầu dòng (1.666), 8% đoạn văn (317), "
        "1% một khối (28). Nhóm không có số: nhãn kém tin cậy; vòng đầu chỉ dùng nhóm có số.",
        "Vẫn là nhãn máy (nhãn bạc): phải lấy mẫu 200–300 cho người gán lại và báo tỷ lệ sai. "
        "Điều khoản dùng đầu ra để huấn luyện: chưa xác minh.",
        "Câu do LLM sinh dài và dễ hơn câu người thật (15,7 so với 6,8 từ; khảo sát RAG, arXiv 2609.14579, "
        "chatbot đại học), nên điểm dev bị thổi phồng; chỉ chấm trên câu người viết.",
        "Eval đầy đủ chưa tải được; 19/100 câu eval trỏ tới thủ tục không có trong kho.",
        "Phải quy ước “bước hiện tại” là “vừa xong bước k” hay “đang ở bước k+1”. "
        "Thủ tục này có bước 2 và 3 cùng nhắc việc bổ sung nên dễ lệch 1 bước."]
EXTAB = ["Ví dụ (rút gọn từ dữ liệu)", "Ví dụ (nhãn minh họa)", "Ví dụ (câu minh họa tự đặt)",
         "Ví dụ", "Ví dụ (bảng minh họa)"]
NAMES = ["Kho thủ tục\n→ tách bước", "Sinh nhãn bạc\n(LLM đọc bản ghi)", "Sinh câu hỏi\ntheo bước",
         "Lọc và chia\ntheo thủ tục", "Bộ test vàng\n(người gán nhãn)"]
ICONS = [icon1, icon2, icon3, icon4, icon5]


def text_h(s):
    return T0 + nl(s, TW) * LH + BP


def main():
    # lượt đo (vẽ ra khung tạm rồi bỏ)
    L.new()
    hE = [f(X0[i], 0) for i, f in enumerate(EX)]
    hW = [text_h(s) for s in WHY]
    hR = [text_h(s) for s in RISK]
    HE, HW, HR = max(hE), max(hW), max(hR)
    print("cao Ví dụ", [round(v, 2) for v in hE], "->", round(HE, 2))
    print("cao Vì sao", [round(v, 2) for v in hW], "->", round(HW, 2))
    print("cao Rủi ro", [round(v, 2) for v in hR], "->", round(HR, 2))

    yE = TOP - HEAD - ICON - VG
    yW = yE - HE - VG
    yR = yW - HW - VG
    bottom = yR - HR
    print("đáy hộp rủi ro y =", round(bottom, 2), "(cần >= 0.3)")

    L.new()
    L.txt(M, 13.12, "A. Chuẩn bị dữ liệu: một thủ tục đi qua 5 bước (ví dụ thật: thủ tục 1.014040)", size=13, w="bold",
          ha="left")
    L.txt(24 - M, 13.31, "Cấp Giấy phép cho phương tiện vận tải phục vụ giải quyết sự cố", size=SZ, st="italic", ha="right")
    L.txt(24 - M, 12.97, "lĩnh vực Đường bộ · tập train · thời hạn 1 ngày làm việc", size=SZ, st="italic", ha="right")
    pb = max(0.1, bottom - 0.12)
    for i in range(5):
        x0 = X0[i]
        L.rbox(x0, pb, CW, TOP - pb, L.TINT["A"], lw=1.0, r=0.3, z=0)
        yh = TOP - HEAD / 2
        L.dot(x0 + 0.4, yh, i + 1, bold=True)
        L.txt(x0 + 0.8, yh, NAMES[i], size=10, w="bold", ha="left")
        if i < 4:
            L.arrow((x0 + CW + 0.04, yh), (x0 + CW + GAP - 0.04, yh), lw=1.5)
        ICONS[i](x0, TOP - HEAD - ICON / 2)
        # Ví dụ
        box(x0, yE, HE)
        tab(x0 + 0.25, yE, EXTAB[i])
        EX[i](x0, yE, off=(HE - hE[i]) * 0.3)
        # Vì sao
        box(x0, yW, HW)
        tab(x0 + 0.25, yW, "Vì sao")
        L.ptext(x0 + PX, yW - T0, WHY[i], TW, size=SZ)
        # Rủi ro
        box(x0, yR, HR, L.TINT["C"])
        tab(x0 + 0.62, yR, "Rủi ro", fc=L.TINT["C"])
        L.warn(x0 + 0.38, yR + 0.02, 0.5)
        L.ptext(x0 + PX, yR - T0, RISK[i], TW, size=SZ)
    L.save("chi_tiet_a_du_lieu")


main()
