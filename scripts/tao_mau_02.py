"""Mẫu 02: bản gọn theo lựa chọn của người dùng.

Đầu ra gồm 3 trường theo thứ tự: hint (trích nguyên văn, đặt TRƯỚC) -> xep_hang (rút gọn) -> quyet_dinh.
Đầu vào: câu hỏi dài + 5 ứng viên rút gọn từ kho thật. Mọi trích dẫn trong hint được kiểm là có nguyên văn
trong câu hỏi hoặc trong ngữ cảnh ứng viên ĐÃ RÚT GỌN (đúng thứ mô hình nhìn thấy).

Chạy: python -I -X utf8 scripts/tao_mau_02.py
Ra  : docs/mau_dataset/mau_02.json và mau_02.chat.jsonl
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tao_mau_dataset as T  # dùng lại pack() và câu hỏi

# quy tắc rút gọn mới (nhỏ hơn mau_01), áp dụng đều cho mọi ứng viên
T.STEP_CHARS, T.DOC_CHARS, T.MAX_DOCS = 280, 110, 4
UNG_VIEN = [T.pack(c) for c in T.ORDER_IN_PROMPT]

SYSTEM = ("Bạn là trợ lý dịch vụ công. Chỉ dựa vào các ứng viên được cung cấp. Trước hết trích nguyên văn các dẫn chứng "
          "(từ câu hỏi và từ ứng viên) kèm một câu nêu ý nghĩa, sau đó xếp hạng ứng viên, rồi quyết định hành động "
          "(tra_loi | hoi_lai | tu_choi) và bước. Dẫn chứng phải chép NGUYÊN VĂN. Chỉ trả về JSON.")

DAU_RA = {
    "hint": [
        {"nguon": "cau_hoi", "trich": "Ngày 4/9/1999, em tôi nhận chuyển nhượng quyền sử dụng 204 m2 đất thổ cư",
         "y": "chuyển quyền từ năm 1999, tức trước ngày 01/8/2024"},
        {"nguon": "cau_hoi", "trich": "Giấy chứng nhận quyền sử dụng đất gốc lại cấp cho Hộ gia đình người hàng xóm đó",
         "y": "bên chuyển quyền đã được cấp Giấy chứng nhận"},
        {"nguon": "cau_hoi", "trich": "em tôi có nhu cầu đăng ký, cấp Giấy chứng nhận quyền sử dụng đất đối với diện tích 204 m2",
         "y": "bên nhận chuyển quyền chưa được cấp Giấy chứng nhận và muốn được cấp"},
        {"nguon": "1.012785", "truong": "ten",
         "trich": "đã chuyển quyền sử dụng đất trước ngày 01 tháng 8 năm 2024 mà bên chuyển quyền đã được cấp Giấy chứng nhận nhưng chưa thực hiện thủ tục chuyển quyền theo quy định",
         "y": "tên thủ tục khớp đủ ba sự thật trên, nên đứng hạng 1"},
        {"nguon": "1.012785", "truong": "ho_so", "trich": "Bản gốc Giấy chứng nhận đã cấp.",
         "y": "mục hồ sơ có thể thiếu vì câu hỏi nói bản gốc đã được nộp lại năm 2006; cần xác minh"},
        {"nguon": "1.013978", "truong": "ten", "trich": "gắn liền với đất lần đầu đối với hộ gia đình, cá nhân, cộng đồng dân cư",
         "y": "đối thủ gần nhất: là đăng ký lần đầu, trong khi thửa đất gốc đã có Giấy chứng nhận"},
        {"nguon": "1.012787", "truong": "ten", "trich": "trong dự án bất động sản",
         "y": "chỉ áp dụng cho dự án bất động sản, không phải đất thổ cư của hộ gia đình"},
        {"nguon": "1.012784", "truong": "ten", "trich": "Tách thửa hoặc hợp thửa đất.",
         "y": "người hỏi không đề nghị tách hay hợp thửa; câu nhắc năm 1999 chưa có quy định tách thửa chỉ là bối cảnh"},
    ],
    "xep_hang": [
        {"hang": 1, "ma": "1.012785", "ly_do": "tên thủ tục khớp tình huống: đã chuyển quyền, bên chuyển quyền đã có Giấy chứng nhận"},
        {"hang": 2, "ma": "1.013978", "ly_do": "đăng ký lần đầu ở cấp xã; đối thủ gần nhất nhưng thửa gốc đã có Giấy chứng nhận"},
        {"hang": 3, "ma": "1.012782", "ly_do": "dành cho người đã được cấp Giấy chứng nhận một phần; em người hỏi chưa có giấy nào"},
        {"hang": 4, "ma": "1.012787", "ly_do": "chỉ cho nhận chuyển nhượng trong dự án bất động sản"},
        {"hang": 5, "ma": "1.012784", "ly_do": "người hỏi không đề nghị tách hay hợp thửa"},
    ],
    "quyet_dinh": {"hanh_dong": "tra_loi", "ma": "1.012785", "nhanh": 0, "buoc_hien_tai": 1, "buoc_ke": 2},
}


def kiem_tra() -> list[str]:
    loi = []
    q = T.squash(T.CAU_HOI)
    ctx = {u["ma"]: u for u in UNG_VIEN}
    for it in DAU_RA["hint"]:
        t = T.squash(it["trich"])
        if it["nguon"] == "cau_hoi":
            if t not in q:
                loi.append(f"[hint/cau_hoi] không thấy nguyên văn: {it['trich'][:70]}")
            continue
        field = ctx[it["nguon"]][it["truong"]]
        hay = " ".join(x if isinstance(x, str) else x["noi_dung"] for x in field) if isinstance(field, list) else field
        if t not in T.squash(hay):
            loi.append(f"[hint/{it['nguon']}.{it['truong']}] không thấy trong ngữ cảnh đã rút gọn: {it['trich'][:70]}")
    ranks = [r["ma"] for r in DAU_RA["xep_hang"]]
    if sorted(ranks) != sorted(T.ORDER_IN_PROMPT):
        loi.append("xep_hang không đủ ứng viên")
    if DAU_RA["quyet_dinh"]["ma"] != ranks[0]:
        loi.append("quyet_dinh.ma khác hạng 1")
    if list(DAU_RA) != ["hint", "xep_hang", "quyet_dinh"]:
        loi.append("sai thứ tự trường đầu ra")
    return loi


def main() -> None:
    loi = kiem_tra()
    if loi:
        print("LỖI, không ghi file:\n" + "\n".join(" - " + l for l in loi))
        sys.exit(1)
    user = {"cau_hoi": T.CAU_HOI, "ung_vien": UNG_VIEN}
    meta = {"id": "mau_02", "so_voi_mau_01": "gọn hơn: bỏ ngu_canh, tra_loi, luu_y; hint đặt trước; xếp hạng rút gọn",
            "nhan": {"trang_thai": "viết tay bởi trợ lý, CHƯA có người kiểm",
                     "canh_bao": "Hạng 1 là cách đọc của người viết dựa trên bản ghi, chưa xác minh pháp lý."},
            "cat_ngu_canh": {"step_chars": T.STEP_CHARS, "doc_chars": T.DOC_CHARS, "max_docs": T.MAX_DOCS}}
    out = T.OUT
    (out / "mau_02.json").write_text(json.dumps({"meta": meta, "system": SYSTEM, "dau_vao": user, "dau_ra": DAU_RA},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
    chat = {"id": "mau_02", "messages": [{"role": "system", "content": SYSTEM},
                                         {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
                                         {"role": "assistant", "content": json.dumps(DAU_RA, ensure_ascii=False)}]}
    (out / "mau_02.chat.jsonl").write_text(json.dumps(chat, ensure_ascii=False) + "\n", encoding="utf-8")
    nu, na = len(chat["messages"][1]["content"]), len(chat["messages"][2]["content"])
    print(f"Kiểm trích dẫn: đạt ({len(DAU_RA['hint'])} dẫn chứng)")
    print(f"Độ dài: đầu vào {nu:,} ký tự (câu hỏi {len(T.CAU_HOI):,}), đầu ra {na:,} ký tự  [mau_01: 23.139 / 6.874]")
    for u in UNG_VIEN:
        print(f"  {u['ma']}: {len(json.dumps(u, ensure_ascii=False)):,} ký tự")


if __name__ == "__main__":
    main()
