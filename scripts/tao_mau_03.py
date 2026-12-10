"""Mẫu 03: bản tối giản cho mô hình rất nhỏ (0,5B-0,8B).

Khác mẫu 02: ngữ cảnh ứng viên là văn bản thường (không JSON), gồm tên + đủ các bước nguyên văn;
đầu ra 3 dòng cố định (dẫn chứng -> xếp hạng -> quyết định), xếp hạng chỉ là danh sách mã, bỏ lý do.
Việc trả lời "giấy tờ gì / cơ quan nào" tra theo mã từ kho, không bắt mô hình viết.

Chạy: python -I -X utf8 scripts/tao_mau_03.py
Ra  : docs/mau_dataset/mau_03.json và mau_03.chat.jsonl
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tao_mau_dataset as T

# Mỗi ứng viên là một khối riêng: tên + ĐỦ mọi bước, nguyên văn (không cắt ký tự).
UNG_VIEN = []
for ma in T.ORDER_IN_PROMPT:
    dong = [f"[{ma}] {T.squash(T.REC[ma]['procedure_name'])}"]
    for nhanh in T.PAR[ma]["branches"]:
        for b in nhanh["steps"]:
            dong.append(f"B{b['number']}: {T.squash(b['text'])}")
    UNG_VIEN.append({"ma": ma, "text": "\n".join(dong)})

SYSTEM = ("Chọn thủ tục đúng cho câu hỏi và bước người dân đang cần. Trả lời đúng 3 dòng: "
          "DẪN CHỨNG (chép nguyên văn), XẾP HẠNG (mã, tốt nhất trước), QUYẾT ĐỊNH (hành động | mã | bước). "
          "Hành động: tra_loi, hoi_lai hoặc tu_choi.")

DAN_CHUNG = [
    ("câu hỏi", "em tôi nhận chuyển nhượng quyền sử dụng 204 m2 đất thổ cư"),
    ("câu hỏi", "Giấy chứng nhận quyền sử dụng đất gốc lại cấp cho Hộ gia đình người hàng xóm đó"),
    ("1.012785", "mà bên chuyển quyền đã được cấp Giấy chứng nhận nhưng chưa thực hiện thủ tục chuyển quyền theo quy định"),
]
XEP_HANG = ["1.012785", "1.013978", "1.012782", "1.012787", "1.012784"]
QUYET_DINH = ("tra_loi", "1.012785", 1)


def render_user() -> str:
    return "CÂU HỎI:\n" + T.CAU_HOI + "\n\nỨNG VIÊN:\n" + "\n\n".join(u["text"] for u in UNG_VIEN)


def render_out() -> str:
    dc = " | ".join(f"[{n}] \"{t}\"" for n, t in DAN_CHUNG)
    return (f"DẪN CHỨNG: {dc}\nXẾP HẠNG: {' > '.join(XEP_HANG)}\n"
            f"QUYẾT ĐỊNH: {QUYET_DINH[0]} | {QUYET_DINH[1]} | bước {QUYET_DINH[2]}")


def kiem_tra() -> list[str]:
    loi = []
    q = T.squash(T.CAU_HOI)
    ctx = {u["ma"]: T.squash(u["text"]) for u in UNG_VIEN}
    for nguon, t in DAN_CHUNG:
        hay = q if nguon == "câu hỏi" else ctx.get(nguon, "")
        if T.squash(t) not in hay:
            loi.append(f"[{nguon}] không thấy nguyên văn: {t[:60]}")
    if sorted(XEP_HANG) != sorted(T.ORDER_IN_PROMPT):
        loi.append("xếp hạng không đủ ứng viên")
    if QUYET_DINH[1] != XEP_HANG[0]:
        loi.append("quyết định khác hạng 1")
    if XEP_HANG[0] == T.ORDER_IN_PROMPT[0]:
        loi.append("gold đứng đầu trong prompt")
    return loi


def main() -> None:
    loi = kiem_tra()
    if loi:
        print("LỖI:\n" + "\n".join(" - " + x for x in loi))
        sys.exit(1)
    user, out = render_user(), render_out()
    meta = {"id": "mau_03", "nhan": "viết tay bởi trợ lý, CHƯA có người kiểm; 1.013978 là đối thủ gần nhất",
            "buoc": "đủ mọi bước, nguyên văn"}
    o = T.OUT
    (o / "mau_03.json").write_text(json.dumps({"meta": meta, "system": SYSTEM, "dau_vao": user, "dau_ra": out},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    chat = {"id": "mau_03", "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user},
                                         {"role": "assistant", "content": out}]}
    (o / "mau_03.chat.jsonl").write_text(json.dumps(chat, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Kiểm trích dẫn: đạt ({len(DAN_CHUNG)} dẫn chứng)")
    print(f"Đầu vào {len(user):,} ký tự (câu hỏi {len(T.CAU_HOI):,}); đầu ra {len(out):,} ký tự")
    print("\n" + out)


if __name__ == "__main__":
    main()
