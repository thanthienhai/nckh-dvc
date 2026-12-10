"""Dựng MỘT mẫu dataset cho mô hình gộp (xếp hạng + chọn bước + giải thích) từ bản ghi thật.

Ứng viên lấy nguyên từ data/raw/procedures.jsonl và data/processed/procedures_steps.jsonl.
Phần ĐẦU RA (nhãn) do người viết tay; script KIỂM TỰ ĐỘNG mọi trích dẫn (cau_hoi / hint) có xuất hiện
NGUYÊN VĂN trong câu hỏi hoặc trong ngữ cảnh ứng viên, nếu không thì báo lỗi và không ghi file.

Chạy: python -I -X utf8 scripts/tao_mau_dataset.py
Ra  : docs/mau_dataset/mau_01.json (đọc cho dễ) và mau_01.chat.jsonl (dạng messages để huấn luyện)
"""
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/mau_dataset"
STEP_CHARS, DOC_CHARS, MAX_DOCS = 1800, 300, 8      # quy tắc cắt ngữ cảnh, áp dụng đều cho mọi ứng viên

REC = {r["code"]: r for r in map(json.loads, (ROOT / "data/raw/procedures.jsonl").open(encoding="utf-8"))}
PAR = {r["code"]: r for r in map(json.loads, (ROOT / "data/processed/procedures_steps.jsonl").open(encoding="utf-8"))}


def nfc(s): return unicodedata.normalize("NFC", s or "")
def squash(s): return re.sub(r"\s+", " ", nfc(s)).strip()
def trunc(s, n): return s if len(s) <= n else s[:n].rstrip() + "…"


def thoi_han(methods: str) -> str:
    vi = {"ONLINE": "trực tuyến", "POSTAL": "bưu chính", "DIRECT": "trực tiếp"}
    out = []
    for ln in methods.split("\n"):
        m = re.match(r"\s*(ONLINE|POSTAL|DIRECT)\s*—\s*(\d+)\s*WORKING_DAY", ln)
        if m:
            out.append(f"{vi[m.group(1)]} {m.group(2)} ngày làm việc")
    return "; ".join(out)


def pack(code: str) -> dict:
    r, p = REC[code], PAR[code]
    steps = [{"so": s["number"], "noi_dung": trunc(squash(s["text"]), STEP_CHARS)}
             for b in p["branches"] for s in b["steps"]]
    docs = [trunc(squash(x), DOC_CHARS) for x in r["profile_components"].split("\n") if x.strip()][:MAX_DOCS]
    cap = "tỉnh" if r["is_province"] else ("xã" if r["is_ward"] else "bộ")
    return {"ma": code, "ten": squash(r["procedure_name"]), "cap": cap,
            "co_quan_thuc_hien": squash(r["executing_agencies"]), "thoi_han": thoi_han(r["execution_methods"]),
            "ho_so": docs, "cac_buoc": steps}


# ------------------------------------------------------------------ ĐẦU VÀO
CAU_HOI = (
    "Ngày 4/9/1999, em tôi nhận chuyển nhượng quyền sử dụng 204 m2 đất thổ cư từ thửa đất gốc có diện tích 374 m2 của người hàng xóm. "
    "Việc chuyển nhượng được thực hiện theo quy định tại Nghị định số 17/1999/NĐ-CP. Hợp đồng chuyển quyền sử dụng đất đã được Chủ tịch UBND cấp huyện ký và đóng dấu xác nhận hợp pháp cùng ngày 4/9/1999. "
    "Tại thời điểm chuyển nhượng năm 1999, Nhà nước chưa có quy định cụ thể về tách thửa, hợp thửa đất. "
    "Hợp đồng chuyển nhượng chỉ ghi tên cá nhân người hàng xóm, trong khi Giấy chứng nhận quyền sử dụng đất gốc lại cấp cho Hộ gia đình người hàng xóm đó. "
    "Diện tích còn lại của thửa đất gốc, người hàng xóm đã tặng cho con và nộp lại bản gốc Giấy chứng nhận quyền sử dụng đất khi UBND cấp huyện cấp Giấy chứng nhận quyền sử dụng đất mới cho người con vào năm 2006. "
    "Người chuyển nhượng (người hàng xóm) đã qua đời từ lâu. "
    "Nay em tôi có nhu cầu đăng ký, cấp Giấy chứng nhận quyền sử dụng đất đối với diện tích 204 m2 đã nhận chuyển nhượng hợp pháp từ năm 1999 nhưng đang gặp vướng mắc do không còn bản gốc Giấy chứng nhận quyền sử dụng đất của thửa đất ban đầu và người chuyển nhượng đã mất. "
    "Tôi xin hỏi, trường hợp này em tôi phải chuẩn bị hồ sơ theo thủ tục nào? Cần những loại giấy tờ gì để thực hiện thủ tục? "
    "Cơ quan nào có thẩm quyền giải quyết hồ sơ cấp Giấy chứng nhận quyền sử dụng đất trong trường hợp này? "
    "Việc người chuyển nhượng (người hàng xóm) đã chết và Giấy chứng nhận quyền sử dụng đất gốc cấp cho Hộ gia đình thì thủ tục cấp Giấy chứng nhận quyền sử dụng đất của em tôi có bị ảnh hưởng hay liên quan đến quyền thừa kế của các thành viên trong gia đình người hàng xóm hay không?"
)

ORDER_IN_PROMPT = ["1.012784", "1.012787", "1.013978", "1.012782", "1.012785"]   # đã xáo, KHÔNG theo hạng đúng
UNG_VIEN = [pack(c) for c in ORDER_IN_PROMPT]

SYSTEM = ("Bạn là trợ lý dịch vụ công. Chỉ dựa vào các ứng viên được cung cấp. Với mỗi câu hỏi: tách sự thật then chốt khỏi "
          "chi tiết kể chuyện, xếp hạng ứng viên, chọn hành động (tra_loi | hoi_lai | tu_choi) và bước, rồi trả lời từng ý hỏi. "
          "Mọi dẫn chứng phải chép NGUYÊN VĂN từ câu hỏi hoặc từ ứng viên; không có căn cứ thì nói rõ là không có. Chỉ trả về JSON.")

# ------------------------------------------------------------------ ĐẦU RA (nhãn viết tay)
DAU_RA = {
    "ngu_canh": {
        "cac_y_hoi": [
            {"so": 1, "trich": "em tôi phải chuẩn bị hồ sơ theo thủ tục nào?"},
            {"so": 2, "trich": "Cần những loại giấy tờ gì để thực hiện thủ tục?"},
            {"so": 3, "trich": "Cơ quan nào có thẩm quyền giải quyết hồ sơ cấp Giấy chứng nhận quyền sử dụng đất trong trường hợp này?"},
            {"so": 4, "trich": "có bị ảnh hưởng hay liên quan đến quyền thừa kế của các thành viên trong gia đình người hàng xóm hay không?"},
        ],
        "su_that_then_chot": [
            {"y": "đã chuyển quyền từ năm 1999, tức trước ngày 01/8/2024",
             "trich": "Ngày 4/9/1999, em tôi nhận chuyển nhượng quyền sử dụng 204 m2 đất thổ cư"},
            {"y": "bên chuyển quyền (hộ gia đình) đã được cấp Giấy chứng nhận",
             "trich": "Giấy chứng nhận quyền sử dụng đất gốc lại cấp cho Hộ gia đình người hàng xóm đó"},
            {"y": "người hỏi là bên nhận chuyển quyền, muốn được cấp Giấy chứng nhận cho phần 204 m2",
             "trich": "em tôi có nhu cầu đăng ký, cấp Giấy chứng nhận quyền sử dụng đất đối với diện tích 204 m2"},
            {"y": "bên chuyển quyền đã mất",
             "trich": "Người chuyển nhượng (người hàng xóm) đã qua đời từ lâu."},
            {"y": "bản gốc Giấy chứng nhận đã được nộp lại khi cấp giấy mới cho người con năm 2006",
             "trich": "nộp lại bản gốc Giấy chứng nhận quyền sử dụng đất khi UBND cấp huyện cấp Giấy chứng nhận quyền sử dụng đất mới cho người con vào năm 2006"},
        ],
        "chi_tiet_khong_dung_de_chon": [
            {"y": "nhắc năm 1999 chưa có quy định tách thửa chỉ là bối cảnh pháp lý, người hỏi không yêu cầu tách thửa",
             "trich": "Nhà nước chưa có quy định cụ thể về tách thửa, hợp thửa đất"},
            {"y": "số nghị định năm 1999 không giúp chọn thủ tục hiện hành",
             "trich": "Nghị định số 17/1999/NĐ-CP"},
        ],
    },
    "xep_hang": [
        {"hang": 1, "ma": "1.012785", "do_chac": "trung_binh",
         "khop": ["tên thủ tục nói đúng tình huống: đã chuyển quyền trước 01/8/2024, bên chuyển quyền đã được cấp Giấy chứng nhận, chưa làm thủ tục chuyển quyền",
                  "Bước 3 có cách xử lý khi bên chuyển quyền không nộp Giấy chứng nhận và khi không rõ địa chỉ bên chuyển quyền"],
         "khong_khop_hoac_can_xac_minh": ["hồ sơ yêu cầu nộp bản gốc Giấy chứng nhận đã cấp, trong khi câu hỏi nói bản gốc đã được nộp lại năm 2006"]},
        {"hang": 2, "ma": "1.013978", "do_chac": "thap",
         "khop": ["hồ sơ có giấy tờ chuyển quyền chưa làm thủ tục chuyển quyền"],
         "khong_khop_hoac_can_xac_minh": ["đây là thủ tục đăng ký đất đai lần đầu ở cấp xã, trong khi câu hỏi nói thửa đất gốc đã có Giấy chứng nhận",
                                          "sẽ lên hạng 1 nếu xác minh được phần 204 m2 chưa có Giấy chứng nhận nào còn hiệu lực"]},
        {"hang": 3, "ma": "1.012782", "do_chac": "thap",
         "khop": ["liên quan đến Giấy chứng nhận đã cấp một phần diện tích"],
         "khong_khop_hoac_can_xac_minh": ["dành cho người đã được cấp Giấy chứng nhận một phần; em của người hỏi chưa có Giấy chứng nhận nào"]},
        {"hang": 4, "ma": "1.012787", "do_chac": "thap",
         "khop": ["có nhận chuyển nhượng quyền sử dụng đất"],
         "khong_khop_hoac_can_xac_minh": ["chỉ áp dụng cho nhận chuyển nhượng trong dự án bất động sản; đất của người hàng xóm là đất thổ cư của hộ gia đình"]},
        {"hang": 5, "ma": "1.012784", "do_chac": "thap",
         "khop": ["câu hỏi có nhắc đến tách thửa, hợp thửa"],
         "khong_khop_hoac_can_xac_minh": ["người hỏi không đề nghị tách hay hợp thửa; hồ sơ của thủ tục này cần đơn đề nghị và bản vẽ tách thửa"]},
    ],
    "quyet_dinh": {
        "hanh_dong": "tra_loi", "ma": "1.012785", "nhanh": 0, "buoc_hien_tai": 1, "buoc_ke": 2,
        "giai_thich_buoc": "người hỏi đang chuẩn bị hồ sơ, chưa nộp: đang ở Bước 1 (nộp hồ sơ); bước kế là Bước 2 (cơ quan tiếp nhận kiểm tra hồ sơ)",
    },
    "tra_loi": [
        {"y_hoi": 1, "noi_dung": "Thủ tục phù hợp nhất trong các ứng viên là 1.012785: Đăng ký, cấp Giấy chứng nhận đối với trường hợp đã chuyển quyền sử dụng đất trước ngày 01/8/2024 mà bên chuyển quyền đã được cấp Giấy chứng nhận nhưng chưa thực hiện thủ tục chuyển quyền."},
        {"y_hoi": 2, "noi_dung": "Hồ sơ theo bản ghi gồm: đơn đăng ký biến động theo Mẫu số 18; hợp đồng, văn bản về chuyển quyền sử dụng đất; giấy tờ chuyển quyền có đủ chữ ký của bên chuyển quyền và bên nhận chuyển quyền; bản gốc Giấy chứng nhận đã cấp. Riêng bản gốc Giấy chứng nhận, Bước 3 có quy định trường hợp bên chuyển quyền không nộp thì thực hiện việc hủy Giấy chứng nhận đã cấp."},
        {"y_hoi": 3, "noi_dung": "Nộp hồ sơ tại Trung tâm Phục vụ hành chính công hoặc Văn phòng đăng ký đất đai hoặc Chi nhánh Văn phòng đăng ký đất đai trên địa bàn cấp tỉnh; cơ quan thực hiện là Văn phòng đăng ký đất đai, Chi nhánh Văn phòng đăng ký đất đai."},
        {"y_hoi": 4, "noi_dung": "Bản ghi không có quy định về quyền thừa kế hay về trường hợp bên chuyển quyền đã mất, nên không thể kết luận có bị ảnh hưởng hay không. Bản ghi chỉ cho biết cơ quan thông báo cho bên chuyển quyền (đăng tin 3 lần nếu không rõ địa chỉ) và chờ 30 ngày; nếu có đơn đề nghị giải quyết tranh chấp thì các bên được hướng dẫn nộp đơn đến cơ quan có thẩm quyền. Nên hỏi trực tiếp Văn phòng đăng ký đất đai về trường hợp này."},
    ],
    "hint": {
        "ly_giai": "Hạng 1 là 1.012785 vì ba sự thật then chốt trong câu chuyện khớp trực tiếp với tên thủ tục: chuyển quyền năm 1999 (trước 01/8/2024), bên chuyển quyền là hộ gia đình đã được cấp Giấy chứng nhận, và bên nhận chưa được cấp Giấy chứng nhận. "
                   "Các thủ tục còn lại bị hạ vì không đúng đối tượng hoặc đúng loại việc: tách thửa không được yêu cầu, thủ tục trong dự án bất động sản không áp dụng cho đất thổ cư của hộ gia đình. "
                   "Mức chắc chắn chỉ ở mức trung bình vì hồ sơ đòi bản gốc Giấy chứng nhận mà câu hỏi nói bản gốc đã được nộp lại, và 1.013978 là đối thủ gần nhất.",
        "dan_chung": [
            {"ma": "1.012785", "truong": "ten",
             "trich": "đã chuyển quyền sử dụng đất trước ngày 01 tháng 8 năm 2024 mà bên chuyển quyền đã được cấp Giấy chứng nhận nhưng chưa thực hiện thủ tục chuyển quyền theo quy định"},
            {"ma": "1.012785", "truong": "cac_buoc",
             "trich": "Thông báo bằng văn bản cho bên chuyển quyền về việc làm thủ tục cấp Giấy chứng nhận cho người nhận chuyển quyền."},
            {"ma": "1.012785", "truong": "cac_buoc",
             "trich": "trường hợp bên chuyển quyền không nộp Giấy chứng nhận đã cấp thì thực hiện việc hủy Giấy chứng nhận đã cấp"},
            {"ma": "1.012785", "truong": "ho_so", "trich": "Bản gốc Giấy chứng nhận đã cấp."},
            {"ma": "1.012785", "truong": "cac_buoc",
             "trich": "Trường hợp không rõ địa chỉ của người chuyển quyền để thông báo thì thực hiện đăng tin 03 lần trên phương tiện thông tin đại chúng ở địa phương"},
            {"ma": "1.013978", "truong": "ten",
             "trich": "gắn liền với đất lần đầu đối với hộ gia đình, cá nhân, cộng đồng dân cư"},
            {"ma": "1.012787", "truong": "ten", "trich": "trong dự án bất động sản"},
            {"ma": "1.012784", "truong": "ten", "trich": "Tách thửa hoặc hợp thửa đất."},
        ],
        "luu_y": [
            "Cần xác minh với Văn phòng đăng ký đất đai: bản gốc Giấy chứng nhận đã nộp lại năm 2006 có làm hồ sơ thiếu mục 'Bản gốc Giấy chứng nhận đã cấp' hay không.",
            "Nếu xác minh được phần 204 m2 không còn Giấy chứng nhận nào có hiệu lực, thủ tục 1.013978 cần được xem lại.",
            "Bản ghi không trả lời được câu hỏi về thừa kế; không được suy đoán ngoài bản ghi.",
        ],
    },
}


# ------------------------------------------------------------------ KIỂM TRỰC TIẾP CÁC TRÍCH DẪN
def kiem_tra() -> list[str]:
    loi = []
    q = squash(CAU_HOI)
    ctx = {u["ma"]: squash(json.dumps(u, ensure_ascii=False)) for u in UNG_VIEN}
    # trích từ câu hỏi
    nc = DAU_RA["ngu_canh"]
    for k in ("cac_y_hoi", "su_that_then_chot", "chi_tiet_khong_dung_de_chon"):
        for it in nc[k]:
            if squash(it["trich"]) not in q:
                loi.append(f"[câu hỏi/{k}] không thấy nguyên văn: {it['trich'][:70]}")
    # trích từ ứng viên
    for it in DAU_RA["hint"]["dan_chung"]:
        t = squash(it["trich"])
        # JSON escape "…"? tìm trong văn bản trước khi json.dumps để tránh lệch dấu thoát
        field = next(u for u in UNG_VIEN if u["ma"] == it["ma"])[it["truong"]]
        hay = squash(json.dumps(field, ensure_ascii=False)) if not isinstance(field, str) else squash(field)
        hay = squash(" ".join(str(x) if isinstance(x, str) else x["noi_dung"] for x in field)) if isinstance(field, list) else hay
        if t not in hay:
            loi.append(f"[hint/{it['ma']}.{it['truong']}] không thấy nguyên văn: {it['trich'][:70]}")
    # nhất quán
    ma_rank = [r["ma"] for r in DAU_RA["xep_hang"]]
    if sorted(ma_rank) != sorted(ORDER_IN_PROMPT):
        loi.append("xep_hang không đủ các ứng viên")
    if DAU_RA["quyet_dinh"]["ma"] != ma_rank[0]:
        loi.append("quyet_dinh.ma khác hạng 1")
    if ORDER_IN_PROMPT[0] == ma_rank[0]:
        loi.append("hạng 1 đứng đầu danh sách đầu vào (nên xáo)")
    return loi


def main() -> None:
    loi = kiem_tra()
    if loi:
        print("LỖI, không ghi file:")
        print("\n".join(" - " + l for l in loi))
        sys.exit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    user = {"cau_hoi": CAU_HOI, "ung_vien": UNG_VIEN}
    meta = {
        "id": "mau_01", "loai": "xep_hang+chon_buoc+hint (một mô hình)",
        "nguon_cau_hoi": "người dùng cung cấp; chưa đối chiếu với bộ eval",
        "nhan": {"trang_thai": "viết tay bởi trợ lý, CHƯA có người kiểm",
                 "canh_bao": "Hạng 1 là cách đọc của người viết dựa trên bản ghi, chưa xác minh pháp lý; 1.013978 là đối thủ gần nhất."},
        "cat_ngu_canh": {"step_chars": STEP_CHARS, "doc_chars": DOC_CHARS, "max_docs": MAX_DOCS, "so_ung_vien": len(UNG_VIEN)},
        "kiem_tra_tu_dong": "mọi trích dẫn trong ngu_canh và hint.dan_chung có nguyên văn trong câu hỏi/ứng viên",
    }
    readable = {"meta": meta, "system": SYSTEM, "dau_vao": user, "dau_ra": DAU_RA}
    (OUT / "mau_01.json").write_text(json.dumps(readable, ensure_ascii=False, indent=2), encoding="utf-8")
    chat = {"id": "mau_01", "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        {"role": "assistant", "content": json.dumps(DAU_RA, ensure_ascii=False)}]}
    (OUT / "mau_01.chat.jsonl").write_text(json.dumps(chat, ensure_ascii=False) + "\n", encoding="utf-8")
    n_user, n_asst = len(chat["messages"][1]["content"]), len(chat["messages"][2]["content"])
    print(f"Kiểm trích dẫn: đạt ({len(DAU_RA['hint']['dan_chung'])} dẫn chứng hint, "
          f"{sum(len(DAU_RA['ngu_canh'][k]) for k in ('cac_y_hoi','su_that_then_chot','chi_tiet_khong_dung_de_chon'))} trích từ câu hỏi)")
    print(f"Độ dài: đầu vào {n_user:,} ký tự (câu hỏi {len(CAU_HOI):,}), đầu ra {n_asst:,} ký tự")
    for u in UNG_VIEN:
        print(f"  {u['ma']}  ho_so={len(u['ho_so'])}  buoc={len(u['cac_buoc'])}  {len(json.dumps(u, ensure_ascii=False)):,} ký tự")


if __name__ == "__main__":
    main()
