"""Mẫu 04: đầu vào như mẫu 03 (văn bản thường), đầu ra là JSON phẳng của một mô hình quyết định, có thêm hint.

Đầu ra: {"hint": [...], "xep_hang": [...mã...], "quyet_dinh": {"hanh_dong", "ma", "buoc"}}
Khóa hint đặt đầu để mô hình sinh dẫn chứng trước khi quyết định.

Chạy: python -I -X utf8 scripts/tao_mau_04.py
Ra  : docs/mau_dataset/mau_04.json và mau_04.chat.jsonl
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tao_mau_03 as M
import tao_mau_dataset as T

SYSTEM = ("Chọn thủ tục đúng cho câu hỏi và bước người dân đang cần. Chỉ trả về JSON với ba khóa theo thứ tự: "
          "hint (các trích dẫn chép NGUYÊN VĂN từ câu hỏi hoặc ứng viên làm căn cứ), xep_hang (mã ứng viên, tốt nhất trước), "
          "quyet_dinh (hanh_dong: tra_loi | hoi_lai | tu_choi; ma; buoc).")

OUT = {
    "hint": [{"nguon": ("cau_hoi" if n == "câu hỏi" else n), "trich": t} for n, t in M.DAN_CHUNG],
    "xep_hang": M.XEP_HANG,
    "quyet_dinh": {"hanh_dong": M.QUYET_DINH[0], "ma": M.QUYET_DINH[1], "buoc": M.QUYET_DINH[2]},
}


def main() -> None:
    loi = M.kiem_tra()
    if list(OUT) != ["hint", "xep_hang", "quyet_dinh"]:
        loi.append("sai thứ tự khóa")
    if OUT["quyet_dinh"]["ma"] != OUT["xep_hang"][0]:
        loi.append("quyet_dinh.ma khác hạng 1")
    if loi:
        print("LỖI:\n" + "\n".join(" - " + x for x in loi))
        sys.exit(1)
    user = M.render_user()
    compact = json.dumps(OUT, ensure_ascii=False)
    meta = {"id": "mau_04", "nhan": "viết tay bởi trợ lý, CHƯA có người kiểm; 1.013978 là đối thủ gần nhất"}
    o = T.OUT
    (o / "mau_04.json").write_text(json.dumps({"meta": meta, "system": SYSTEM, "dau_vao": user, "dau_ra": OUT},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    chat = {"id": "mau_04", "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user},
                                         {"role": "assistant", "content": compact}]}
    (o / "mau_04.chat.jsonl").write_text(json.dumps(chat, ensure_ascii=False) + "\n", encoding="utf-8")
    json.loads(chat["messages"][2]["content"])  # đầu ra phải là JSON hợp lệ
    print(f"Kiểm trích dẫn: đạt. Đầu vào {len(user):,} ký tự; đầu ra {len(compact):,} ký tự (JSON hợp lệ)")
    print(json.dumps(OUT, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
