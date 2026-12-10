"""Gói prompt để dán vào chat app (ChatGPT, Gemini, Claude, NotebookLM...) và đọc câu trả lời bằng regex.

Ba loại việc (--kieu):
  cau_hoi        : LLM viết câu hỏi cho từng thủ tục đích trong gold_batch_*.json (đầu ra của xay_dataset.py chon).
  ngoai_pham_vi  : LLM viết câu hỏi ngoài phạm vi, dùng làm mẫu từ chối.
  giai_mu        : LLM khác giải lại các mẫu trong train.jsonl / dev.jsonl mà không thấy nhãn, để bắt nhãn sai.

Hai lệnh:
  tao : ghi các file prompt vào <pilot>/webchat/<kieu>/prompt_*.txt và tạo thư mục tra_loi/.
  doc : đọc mọi file .txt / .md trong <pilot>/webchat/<kieu>/tra_loi/ (mỗi file là một câu trả lời chép từ chat app),
        tách bằng regex, kiểm tra, rồi ghi:
          cau_hoi       -> <pilot>/questions_batch_webchat.json (+ prompt_lam_lai.txt cho mục thiếu hoặc bị loại)
          ngoai_pham_vi -> <pilot>/ngoai_pham_vi_webchat.json
          giai_mu       -> <pilot>/giai_mu.json

Định dạng LLM phải trả về, mỗi mục một dòng, các trường ngăn bằng "@@":
  cau_hoi       : @@ s000 @@ <câu hỏi> @@
  ngoai_pham_vi : @@ n000 @@ <loại> @@ <câu hỏi> @@
  giai_mu       : @@ m001 @@ <mã thủ tục | KHONG> @@ <số bước | 0> @@ <mã khác cũng khớp | KHONG> @@

Chạy:
  python -I -X utf8 scripts/prompt_webchat.py tao --kieu cau_hoi
  python -I -X utf8 scripts/prompt_webchat.py doc --kieu cau_hoi
  python -I -X utf8 scripts/prompt_webchat.py tao --kieu ngoai_pham_vi --n 100
  python -I -X utf8 scripts/prompt_webchat.py tao --kieu giai_mu
"""
import argparse
import collections
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from xay_dataset import PILOT, ROOT, khoa, kiem_l1, read_json, squash  # noqa: E402

MAU = ROOT / "prompts" / "webchat"
FILE_MAU = {"cau_hoi": "01_sinh_cau_hoi.txt", "ngoai_pham_vi": "02_ngoai_pham_vi.txt", "giai_mu": "03_giai_mu.txt"}
TIEN_TO = {"cau_hoi": "s", "ngoai_pham_vi": "n", "giai_mu": "m"}
SO_TRUONG = {"cau_hoi": 1, "ngoai_pham_vi": 2, "giai_mu": 3}

LOAI_NGOAI = ("quy_dinh_chung", "phan_anh", "tra_cuu_ho_so", "khong_lien_quan", "tu_van_ca_nhan")
CHU_DE = ("giao thông và phương tiện", "nhà đất và xây dựng", "y tế và bảo hiểm", "giáo dục và thi cử",
          "việc làm và tiền lương", "thuế và kinh doanh", "hộ tịch và gia đình", "điện, nước, internet và mua sắm",
          "nông nghiệp và môi trường", "an ninh trật tự và khiếu nại")
TI_LE_DEV = 5                      # cứ 5 câu ngoài phạm vi thì 1 câu vào dev

# ------------------------------------------------------------------ regex đọc câu trả lời
# Đầu mỗi bản ghi: "@@ s000 @@". Chịu được dấu ` hoặc ** bọc quanh mã. Nhận mọi chữ cái đứng đầu mã
# (kể cả mã ví dụ x000) để biết bản ghi trước kết thúc ở đâu; lọc theo loại việc ở hàm tach.
RE_DAU = re.compile(r"@@[\s`*]*([a-z]\d{3,})[\s`*]*@@")
# Chú thích nguồn mà NotebookLM hay chèn: [1], [1, 2], [3-5]
RE_CHU_THICH = re.compile(r"\s*\[\d+(?:\s*[,\-–]\s*\d+)*\]")
RE_MA = re.compile(r"\d\.\d{6}")   # mã thủ tục, ví dụ 1.012749


def lam_sach(s: str) -> str:
    s = RE_CHU_THICH.sub("", s)
    s = s.replace("**", "").replace("`", "")
    s = squash(s)
    return s.strip("\"“”' ").strip()


def tach(text: str, tien_to: str, so_truong: int):
    """Trả về (bản ghi, lỗi). Bản ghi: [(mã mục, [trường 1, ...])] theo thứ tự xuất hiện."""
    text = unicodedata.normalize("NFC", text).replace("\r", "").replace("＠", "@")
    dau = list(RE_DAU.finditer(text))
    ban_ghi, loi = [], []
    for i, m in enumerate(dau):
        if m.group(1)[0] != tien_to:
            continue                                   # mã ví dụ (x000) hoặc mã của loại việc khác
        than = text[m.end():dau[i + 1].start() if i + 1 < len(dau) else len(text)]
        phan = than.split("@@")
        if len(phan) > so_truong:                      # có dấu @@ đóng: lấy đúng số trường, bỏ phần thừa phía sau
            truong = phan[:so_truong]
        else:                                          # thiếu dấu @@ đóng: trường cuối chỉ lấy đến hết dòng
            truong = phan[:-1] + [phan[-1].strip("\n").split("\n")[0]]
        truong = [lam_sach(t) for t in truong]
        if len(truong) < so_truong or not all(truong):
            loi.append(f"{m.group(1)}: thiếu trường (cần {so_truong}, đọc được {sum(bool(t) for t in truong)})")
            continue
        ban_ghi.append((m.group(1), truong))
    return ban_ghi, loi


def doc_tra_loi(thu_muc: Path, kieu: str):
    """Đọc mọi file trả lời, cũ trước mới sau. Trả về [(tên file, mã mục, trường)] và danh sách lỗi."""
    tep = sorted([f for f in (thu_muc / "tra_loi").glob("*") if f.suffix.lower() in (".txt", ".md")],
                 key=lambda f: (f.stat().st_mtime, f.name))
    if not tep:
        sys.exit(f"Chưa có file trả lời nào trong {thu_muc / 'tra_loi'} (lưu mỗi câu trả lời thành một file .txt).")
    tat_ca, loi = [], []
    for f in tep:
        bg, l = tach(f.read_text(encoding="utf-8-sig"), TIEN_TO[kieu], SO_TRUONG[kieu])
        if not bg:
            loi.append(f"{f.name}: không đọc được bản ghi nào")
        loi += [f"{f.name}: {x}" for x in l]
        trung = [k for k, v in collections.Counter(i for i, _ in bg).items() if v > 1]
        loi += [f"{f.name}: mã {k} lặp lại trong cùng file, lấy dòng cuối" for k in trung]
        tat_ca += [(f.name, i, t) for i, t in bg]
    print(f"Đọc {len(tep)} file trả lời, {len(tat_ca)} bản ghi.")
    return tat_ca, loi


def in_loi(tieu_de, ds, toi_da=30):
    if ds:
        print(f"{tieu_de} ({len(ds)}):")
        for x in ds[:toi_da]:
            print("  - " + x)
        if len(ds) > toi_da:
            print(f"  ... và {len(ds) - toi_da} dòng nữa")


def dien(mau: str, **kw) -> str:
    for k, v in kw.items():
        mau = mau.replace("{{" + k + "}}", str(v))
    con = re.findall(r"\{\{\w+\}\}", mau)
    assert not con, f"chưa điền hết chỗ trống: {con}"
    return mau


def ghi_prompt(thu_muc: Path, ten: str, noi_dung: str):
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "tra_loi").mkdir(exist_ok=True)
    (thu_muc / ten).write_text(noi_dung, encoding="utf-8")
    return len(noi_dung)


def doc_gold(pilot: Path):
    gold = {}
    for f in sorted(pilot.glob("gold_batch_*.json")):
        for it in read_json(f):
            gold[it["id"]] = it
    if not gold:
        sys.exit(f"Không có gold_batch_*.json trong {pilot}. Chạy trước: xay_dataset.py chon")
    return gold


def khoi_thu_tuc(it: dict, ghi_chu: str = "") -> str:
    dong = [f"=== MỤC {it['id']} ===", f"Tên thủ tục: {it['ten']}", f"Lĩnh vực: {it['danh_muc']}", "Các bước:"]
    dong += [f"B{b['so']}: {b['noi_dung']}" for b in it["cac_buoc"]]
    dong += [f"BƯỚC CẦN HỎI: B{it['buoc_muc_tieu']}", f"KIỂU CÂU HỎI: {it['kieu']}"]
    if ghi_chu:
        dong.append(f"LẦN TRƯỚC BỊ LOẠI VÌ: {ghi_chu}")
    return "\n".join(dong)


# ------------------------------------------------------------------ cau_hoi
def tao_cau_hoi(a, thu_muc):
    mau = (MAU / FILE_MAU["cau_hoi"]).read_text(encoding="utf-8")
    gold = list(doc_gold(a.pilot).values())
    for f in thu_muc.glob("prompt_lo_*.txt"):
        f.unlink()
    kt = []
    for b in range(0, len(gold), a.moi_lo):
        lo = gold[b:b + a.moi_lo]
        kt.append(ghi_prompt(thu_muc, f"prompt_lo_{b // a.moi_lo:03d}.txt",
                             dien(mau, SO_MUC=len(lo), GHI_CHU_LAM_LAI="",
                                  DU_LIEU="\n\n".join(khoi_thu_tuc(it) for it in lo))))
    print(f"Đã ghi {len(kt)} prompt cho {len(gold)} thủ tục vào {thu_muc} "
          f"(mỗi prompt {min(kt):,}–{max(kt):,} ký tự).")


def doc_cau_hoi(a, thu_muc):
    gold = doc_gold(a.pilot)
    tat_ca, loi = doc_tra_loi(thu_muc, "cau_hoi")
    cau = {}
    for ten, i, (c,) in tat_ca:                        # file mới hơn ghi đè file cũ
        if i in gold:
            cau[i] = c
        else:
            loi.append(f"{ten}: mã {i} không có trong gold_batch")
    hong = {}
    for i, c in cau.items():
        l1 = kiem_l1({"cau_hoi": c}, gold[i]["ten"])
        if l1:
            hong[i] = "; ".join(l1)
    thieu = [i for i in gold if i not in cau]
    trung = collections.defaultdict(list)
    for i, c in cau.items():
        trung[khoa(c)].append(i)
    loi += [f"các mã {', '.join(v)} có câu hỏi giống hệt nhau" for v in trung.values() if len(v) > 1]

    dat = [{"id": i, "cau_hoi": c} for i, c in sorted(cau.items()) if i not in hong]
    (a.pilot / "questions_batch_webchat.json").write_text(json.dumps(dat, ensure_ascii=False, indent=1), encoding="utf-8")
    in_loi("Lỗi định dạng", loi)
    in_loi("Câu không qua luật L1", [f"{i}: {v} | {cau[i][:80]}" for i, v in hong.items()])
    print(f"Kết quả: {len(dat)}/{len(gold)} câu đạt, {len(hong)} câu bị L1 loại, {len(thieu)} mục chưa có câu.")
    print(f"Đã ghi {a.pilot / 'questions_batch_webchat.json'}")

    lam_lai = [(i, hong.get(i, "")) for i in gold if i in hong or i in thieu]
    f_lam_lai = thu_muc / "prompt_lam_lai.txt"
    if lam_lai:
        mau = (MAU / FILE_MAU["cau_hoi"]).read_text(encoding="utf-8")
        ghi_chu = ("LƯU Ý: đây là các mục phải viết lại. Mục nào có dòng \"LẦN TRƯỚC BỊ LOẠI VÌ\" thì câu mới "
                   "phải tránh đúng lỗi đó.\n\n")
        f_lam_lai.write_text(dien(mau, SO_MUC=len(lam_lai), GHI_CHU_LAM_LAI=ghi_chu,
                                  DU_LIEU="\n\n".join(khoi_thu_tuc(gold[i], ly_do) for i, ly_do in lam_lai)),
                             encoding="utf-8")
        print(f"Còn {len(lam_lai)} mục phải làm lại: dán {f_lam_lai} vào chat app, lưu câu trả lời vào tra_loi/, "
              "rồi chạy lại lệnh doc.")
        print("Muốn lắp ngay với số câu đang có: xay_dataset.py lap --cho-phep-thieu")
    elif f_lam_lai.exists():
        f_lam_lai.unlink()


# ------------------------------------------------------------------ ngoai_pham_vi
def tao_ngoai(a, thu_muc):
    mau = (MAU / FILE_MAU["ngoai_pham_vi"]).read_text(encoding="utf-8")
    moi_lo = max(len(LOAI_NGOAI), a.moi_lo - a.moi_lo % len(LOAI_NGOAI))     # chia hết cho 5 loại
    so_lo = -(-a.n // moi_lo)
    for lo in range(so_lo):
        dau = a.bat_dau + lo * moi_lo
        chu_de = ", ".join(CHU_DE[(dau // moi_lo * 3 + j) % len(CHU_DE)] for j in range(3))
        ghi_prompt(thu_muc, f"prompt_n{dau:03d}.txt",
                   dien(mau, SO_MUC=moi_lo, MOI_LOAI=moi_lo // len(LOAI_NGOAI), CHU_DE=chu_de,
                        ID_DAU=f"n{dau:03d}", ID_CUOI=f"n{dau + moi_lo - 1:03d}"))
    print(f"Đã ghi {so_lo} prompt, mỗi prompt xin {moi_lo} câu (mã n{a.bat_dau:03d}–n{a.bat_dau + so_lo * moi_lo - 1:03d}) "
          f"vào {thu_muc}. Mỗi prompt dán vào một cuộc trò chuyện mới.")


def doc_ngoai(a, thu_muc):
    tat_ca, loi = doc_tra_loi(thu_muc, "ngoai_pham_vi")
    muc = {}
    for ten, i, (loai, c) in tat_ca:
        if loai not in LOAI_NGOAI:
            loi.append(f"{ten}: {i} có loại lạ '{loai[:30]}', ghi thành 'khac'")
            loai = "khac"
        muc[i] = (loai, c)
    hong, da_co, dat = {}, {}, []
    for i, (loai, c) in sorted(muc.items()):
        l1 = kiem_l1({"cau_hoi": c}, None)
        if khoa(c) in da_co:
            l1.append(f"trùng với {da_co[khoa(c)]}")
        if l1:
            hong[i] = "; ".join(l1)
            continue
        da_co[khoa(c)] = i
        dat.append({"id": i, "cau_hoi": c, "loai": loai,
                    "split": "dev" if len(dat) % TI_LE_DEV == TI_LE_DEV - 1 else "train"})
    (a.pilot / "ngoai_pham_vi_webchat.json").write_text(json.dumps(dat, ensure_ascii=False, indent=1), encoding="utf-8")
    in_loi("Lỗi định dạng", loi)
    in_loi("Câu bị loại", [f"{i}: {v} | {muc[i][1][:80]}" for i, v in hong.items()])
    print(f"Kết quả: {len(dat)} câu đạt ({dict(collections.Counter(x['loai'] for x in dat))}; "
          f"{sum(x['split'] == 'dev' for x in dat)} câu vào dev), {len(hong)} câu bị loại.")
    print(f"Đã ghi {a.pilot / 'ngoai_pham_vi_webchat.json'}")
    print("Nhắc: máy không biết câu nào thật sự ngoài phạm vi. Mẫu từ chối dựng từ các câu này vẫn cần người duyệt.")


# ------------------------------------------------------------------ giai_mu
def doc_mau(pilot: Path):
    mau = []
    for sp in ("train", "dev"):
        f = pilot / f"{sp}.jsonl"
        if f.exists():
            mau += [dict(json.loads(l), split=sp) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    if not mau:
        sys.exit(f"Không có train.jsonl / dev.jsonl trong {pilot}. Chạy trước: xay_dataset.py lap")
    return mau


def tao_giai_mu(a, thu_muc):
    mau_prompt = (MAU / FILE_MAU["giai_mu"]).read_text(encoding="utf-8")
    mau = doc_mau(a.pilot)
    random.Random(a.seed).shuffle(mau)                 # mã mù m001.. không lộ loại mẫu, thứ tự không theo split
    anh_xa, khoi = {}, []
    for k, x in enumerate(mau, 1):
        mm = f"m{k:03d}"
        anh_xa[mm] = x["id"]
        khoi.append(f"=== MỤC {mm} ===\n{x['messages'][1]['content']}")
    for f in thu_muc.glob("prompt_lo_*.txt"):
        f.unlink()
    lo, cac_lo = [], []
    for kh in khoi:                                    # gói theo số ký tự, không cắt ngang một mẫu
        if lo and sum(len(z) for z in lo) + len(kh) > a.ky_tu_moi_lo:
            cac_lo.append(lo)
            lo = []
        lo.append(kh)
    cac_lo.append(lo)
    kt = [ghi_prompt(thu_muc, f"prompt_lo_{i:03d}.txt", dien(mau_prompt, SO_MUC=len(lo), DU_LIEU="\n\n\n".join(lo)))
          for i, lo in enumerate(cac_lo)]
    (thu_muc / "anh_xa.json").write_text(json.dumps(anh_xa, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {len(kt)} prompt cho {len(mau)} mẫu vào {thu_muc} (mỗi prompt {min(kt):,}–{max(kt):,} ký tự, "
          f"{min(len(l) for l in cac_lo)}–{max(len(l) for l in cac_lo)} mẫu).")
    print("Mỗi chat app (người giải) lưu câu trả lời vào file riêng, ví dụ tra_loi/gemini_lo_000.txt.")


def doc_giai_mu(a, thu_muc):
    anh_xa = read_json(thu_muc / "anh_xa.json")
    mau = {x["id"]: x for x in doc_mau(a.pilot)}
    tat_ca, loi = doc_tra_loi(thu_muc, "giai_mu")
    phieu = collections.defaultdict(dict)              # id mẫu -> {người giải: phiếu}
    for ten, mm, (ma, buoc, khac) in tat_ca:
        if mm not in anh_xa or anh_xa[mm] not in mau:
            loi.append(f"{ten}: mã {mm} không có trong anh_xa.json (dữ liệu đã dựng lại sau khi tạo prompt?)")
            continue
        x = mau[anh_xa[mm]]
        ung_vien = set(re.findall(r"^\[\s*([^\]]+?)\s*\]", x["messages"][1]["content"], flags=re.M))
        ma_doc = RE_MA.search(ma)
        ma_doc = ma_doc.group(0) if ma_doc else None
        if ma_doc is None and "KHONG" not in ma.upper() and "KHÔNG" not in ma.upper():
            loi.append(f"{ten}: {mm} có trường thủ tục không đọc được: '{ma[:30]}'")
            continue
        if ma_doc and ma_doc not in ung_vien:
            loi.append(f"{ten}: {mm} chọn mã {ma_doc} không nằm trong ứng viên")
            continue
        so = re.search(r"\d+", buoc)
        nguoi = re.sub(r"[_\-. ]*(lo|lô)?[_\-. ]*\d*$", "", Path(ten).stem, flags=re.I) or Path(ten).stem
        phieu[x["id"]][nguoi] = {"ma": ma_doc, "buoc": int(so.group(0)) if (so and ma_doc) else None,
                                 "ma_khac": sorted(set(RE_MA.findall(khac)) & ung_vien - {ma_doc})}

    ket_qua, dem = [], collections.Counter()
    for i, x in mau.items():
        nhan = json.loads(x["messages"][2]["content"])
        ph = phieu.get(i, {})
        van_de = []
        for nguoi, p in ph.items():
            if p["ma"] != nhan["ma"]:
                van_de.append(f"{nguoi}: chọn {p['ma'] or 'KHONG'}, nhãn là {nhan['ma'] or 'tu_choi'}")
            elif p["buoc"] != nhan["buoc"]:
                van_de.append(f"{nguoi}: đúng thủ tục nhưng chọn bước {p['buoc']}, nhãn là bước {nhan['buoc']}")
            if p["ma_khac"]:
                van_de.append(f"{nguoi}: cho rằng {', '.join(p['ma_khac'])} cũng khớp")
        trang_thai = "chua_giai" if not ph else "can_xem" if van_de else "dong_y"
        dem[trang_thai] += 1
        ket_qua.append({"id": i, "split": x["split"], "loai": x.get("meta", {}).get("loai"), "nhan": nhan,
                        "trang_thai": trang_thai, "van_de": van_de, "phieu": ph,
                        "cau_hoi": x["messages"][1]["content"].split("\n\nỨNG VIÊN:")[0].replace("CÂU HỎI:\n", "")})
    (a.pilot / "giai_mu.json").write_text(json.dumps(ket_qua, ensure_ascii=False, indent=1), encoding="utf-8")
    in_loi("Lỗi định dạng", loi)
    in_loi("Mẫu cần người xem lại", [f"{k['id']} ({k['loai']}): " + " | ".join(k["van_de"])
                                     for k in ket_qua if k["trang_thai"] == "can_xem"])
    print(f"Kết quả trên {len(mau)} mẫu: {dem['dong_y']} đồng ý với nhãn, {dem['can_xem']} cần xem lại, "
          f"{dem['chua_giai']} chưa có ai giải. Người giải: {sorted({n for p in phieu.values() for n in p})}")
    print(f"Đã ghi {a.pilot / 'giai_mu.json'}. Lệnh này không sửa train.jsonl / dev.jsonl.")


LENH = {("tao", "cau_hoi"): tao_cau_hoi, ("doc", "cau_hoi"): doc_cau_hoi,
        ("tao", "ngoai_pham_vi"): tao_ngoai, ("doc", "ngoai_pham_vi"): doc_ngoai,
        ("tao", "giai_mu"): tao_giai_mu, ("doc", "giai_mu"): doc_giai_mu}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("lenh", choices=["tao", "doc"])
    ap.add_argument("--kieu", required=True, choices=list(FILE_MAU))
    ap.add_argument("--pilot", type=Path, default=PILOT, help="thư mục dữ liệu (cùng thư mục với xay_dataset.py)")
    ap.add_argument("--moi-lo", type=int, default=0, help="số mục mỗi prompt (mặc định: cau_hoi 10, ngoai_pham_vi 20)")
    ap.add_argument("--n", type=int, default=40, help="ngoai_pham_vi: tổng số câu cần xin")
    ap.add_argument("--bat-dau", type=int, default=0, help="ngoai_pham_vi: mã bắt đầu (để xin thêm mà không trùng mã)")
    ap.add_argument("--ky-tu-moi-lo", type=int, default=45000, help="giai_mu: số ký tự dữ liệu tối đa mỗi prompt")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    a.moi_lo = a.moi_lo or {"cau_hoi": 10, "ngoai_pham_vi": 20, "giai_mu": 0}[a.kieu]
    LENH[(a.lenh, a.kieu)](a, a.pilot / "webchat" / a.kieu)
