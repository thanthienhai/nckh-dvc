"""Xây bộ dữ liệu huấn luyện (bản thử nghiệm nhỏ) cho mô hình chọn thủ tục + chọn bước.

Theo docs/2026-12-08-pipeline-du-lieu-function-calling.md. Hai giai đoạn, câu hỏi được sinh TRƯỚC
khi dựng tập ứng viên:

  chon : chọn thủ tục đích, bước mục tiêu (cân bằng giữa các bước), kiểu câu hỏi.
         Thủ tục nào cũng có thể làm đích (mọi kiểu tách bước, mọi số bước), trừ thủ tục nhiều nhánh,
         thủ tục có số bước không liền nhau, không có bước nào đủ dài để hỏi, hoặc quá dài.
         Ghi plan.json và gold_batch_*.json để đưa cho người/LLM viết câu hỏi.
         Gói này KHÔNG chứa tên thủ tục nhiễu nào (lúc này chưa có danh sách nhiễu).
  lap  : đọc questions_batch_*.json (và ngoai_pham_vi_*.json nếu có), rồi với từng câu hỏi:
         1. kiểm tra luật L1 trên câu hỏi; câu không đạt bị loại, ghi vào l1_loai.json;
         2. dựng tập ứng viên theo câu hỏi (lớp tương đương, lọc theo điểm đáp án đúng,
            lấy nhiễu vùng mơ hồ, K theo tầng độ khó, thêm một nhiễu dễ);
         3. tạo mẫu không có đáp án theo ba kiểu: bo_dich, retriever_bo_sot, ngoai_pham_vi;
         4. đếm token cả mẫu; vượt giới hạn thì bớt ứng viên (không cắt nội dung bước),
            bớt hết mức mà vẫn vượt thì loại mẫu;
         5. ghi train.jsonl / dev.jsonl, mỗi dòng có thêm khoá "meta".

Mẫu = hội thoại 3 tin nhắn (system, user, assistant). Mỗi ứng viên là một khối riêng gồm
"[mã] tên" và ĐỦ các bước nguyên văn. Đầu ra là JSON phẳng, KHÔNG có hint:
  {"hanh_dong": "tra_loi|tu_choi", "ma": "<mã>|null", "buoc": <số>|null}

File tuỳ chọn:
  <pilot>/ngoai_pham_vi_*.json : [{"id": "n000", "cau_hoi": "...", "split": "train|dev"}] (đầu ra prompt 05)
  data/processed/eq_them.json  : [["mã A", "mã B"], ...] các nhóm người duyệt xác nhận là trùng nhau

Chạy: python -I -X utf8 scripts/xay_dataset.py chon [--n 40 --seed 42]
      python -I -X utf8 scripts/xay_dataset.py lap  [--max-tokens 8192 --k 0]
"""
import argparse
import collections
import json
import math
import random
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline_bm25 import BM25, syllables, tok_uni_bi  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "data" / "processed" / "pilot"
RAW = ROOT / "data" / "raw" / "procedures.jsonl"
STEPS = ROOT / "data" / "processed" / "procedures_steps.jsonl"
SPLIT = ROOT / "data" / "processed" / "split.json"
EQ_THEM = ROOT / "data" / "processed" / "eq_them.json"

# --- giới hạn độ dài
MAX_TOKENS = 8192                  # giới hạn token của cả mẫu (phải khớp max_length khi huấn luyện)
TOKENIZER = "Qwen/Qwen3-0.6B"      # dùng tạm, cùng họ với model đích; đổi bằng --tokenizer
KY_TU_MOI_TOKEN = 2.8              # chỉ dùng với --uoc-luong-token; đo trên pilot là 3,2–3,4, lấy dè dặt hơn

# --- tập ứng viên (các ngưỡng là gợi ý, chưa hiệu chỉnh trên dữ liệu)
K_TANG = (4, 6, 8)                 # số ứng viên theo tầng: dễ, vừa, khó
NGUONG_TANG = (0.30, 0.10)         # khoảng cách điểm tương đối giữa đích và nhiễu gần nhất
K_MIN = 3                          # bớt ứng viên vì quá dài cũng không xuống dưới mức này
TAU = 0.95                         # bỏ nhiễu có điểm > TAU * điểm của đích (nghi là đáp án đúng khác)
SIMANS_A, SIMANS_B = 8.0, -0.10    # trọng số lấy nhiễu: exp(-A * ((s - s_dich) / s_dich - B)^2)
SO_LANG_GIENG = 20                 # số láng giềng theo tên và số kết quả retriever đưa vào nguồn nhiễu

# --- chọn thủ tục đích
BUOC_MIN_KY_TU = 30                # bước ngắn hơn mức này ("Nhận kết quả") không làm bước mục tiêu

# --- mẫu không có đáp án
TI_LE_BO_DICH = 0.10
TI_LE_BO_SOT = 0.05
TI_LE_DUYET_NGAU_NHIEN = 0.20      # phần mẫu không có đáp án còn lại ở train cần người kiểm

SYSTEM = ("Bạn chọn thủ tục đúng cho câu hỏi của người dân và bước họ đang cần, chỉ trong các ứng viên được đưa ra. "
          "Chỉ trả về JSON: {\"hanh_dong\": \"tra_loi\" | \"tu_choi\", \"ma\": mã ứng viên hoặc null, \"buoc\": số bước hoặc null}. "
          "Nếu không ứng viên nào phù hợp thì hanh_dong là tu_choi, ma và buoc là null.")
TU_CHOI = {"hanh_dong": "tu_choi", "ma": None, "buoc": None}

# --- luật L1 trên câu hỏi
RE_PHU_DINH = re.compile(r"chứ không|không phải|chưa phải|chứ chưa|không thuộc|cũng không", re.I)
RE_SO_BUOC = re.compile(r"\b(?:[Bb]ước|B)\s*\d")
RE_SO_HIEU = re.compile(r"\d+/\d{4}/")
_DAU_THANH = "\u0300\u0301\u0303\u0309\u0323"


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).strip()


def khoa(s: str) -> str:
    """Khoá so trùng: chữ thường, bỏ dấu câu, và không phụ thuộc vị trí đặt dấu thanh ("Ủy" == "Uỷ")."""
    out = []
    for w in syllables(s):
        d = unicodedata.normalize("NFD", w)
        thanh = "".join(sorted(c for c in d if c in _DAU_THANH))
        out.append(unicodedata.normalize("NFC", "".join(c for c in d if c not in _DAU_THANH)) + thanh)
    return " ".join(out)


def read_json(path):
    return json.load(open(path, encoding="utf-8"))


def load_all():
    # Hai mã trong kho có dấu cách ở đầu (" 1.014325", " 1.014489"): bỏ đi để mã hiển thị và mã trong nhãn sạch.
    raw = {r["code"].strip(): r for r in (json.loads(l) for l in open(RAW, encoding="utf-8") if l.strip())}
    par = {r["code"].strip(): r for r in (json.loads(l) for l in open(STEPS, encoding="utf-8") if l.strip())}
    sp = read_json(SPLIT)
    by_fid = {r["formality_id"]: c for c, r in raw.items()}
    groups = {k: [by_fid[f] for f in sp[k] if f in by_fid and by_fid[f] in par]
              for k in ("train", "dev", "eval_heldout")}
    return raw, par, groups


def flat_steps(p):
    return [(s["number"], squash(s["text"])) for b in p["branches"] for s in b["steps"]]


def ung_vien_text(code, raw, par):
    lines = [f"[{code}] {squash(raw[code]['procedure_name'])}"]
    for n, t in flat_steps(par[code]):
        lines.append(f"B{n}: {t}")
    return "\n".join(lines)


def messages(cau, cands, ans, raw, par):
    user = "CÂU HỎI:\n" + cau + "\n\nỨNG VIÊN:\n" + "\n\n".join(ung_vien_text(c, raw, par) for c in cands)
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user},
            {"role": "assistant", "content": json.dumps(ans, ensure_ascii=False)}]


# ------------------------------------------------------------------ đếm token
class DemToken:
    """Đếm token của cả mẫu đúng như lúc huấn luyện (có chat template)."""

    def __init__(self, ten: str, uoc_luong: bool):
        self.tk = None
        if uoc_luong:
            print(f"CẢNH BÁO: ước lượng token bằng {KY_TU_MOI_TOKEN} ký tự/token, không phải số đếm thật.")
            return
        try:
            from transformers import AutoTokenizer
            self.tk = AutoTokenizer.from_pretrained(ten)
        except Exception as e:  # thiếu thư viện, không có mạng, sai tên
            sys.exit(f"Không nạp được tokenizer '{ten}': {type(e).__name__}: {e}\n"
                     "Sửa --tokenizer, hoặc thêm --uoc-luong-token để ước lượng theo số ký tự.")

    def van_ban(self, s: str) -> int:
        if self.tk is None:
            return math.ceil(len(s) / KY_TU_MOI_TOKEN)
        return len(self.tk(s).input_ids)

    def mau(self, msgs) -> int:
        if self.tk is None:
            return math.ceil(sum(len(m["content"]) for m in msgs) / KY_TU_MOI_TOKEN) + 16
        return len(self.tk(self.tk.apply_chat_template(msgs, tokenize=False)).input_ids)


# ------------------------------------------------------------------ lớp tương đương
def xay_eq(raw, par):
    """Trả về (lop, cung_ten).

    lop[code]      : mã đại diện của lớp tương đương Eq (cùng tên VÀ cùng các bước, hoặc người duyệt đã gộp).
    cung_ten[code] : mọi mã cùng tên (gồm cả Eq). Cùng tên nhưng khác bước là cặp CHƯA có người duyệt,
                     nên không dùng làm nhiễu cho nhau.
    """
    cha = {c: c for c in par}

    def goc(c):
        while cha[c] != c:
            cha[c] = cha[cha[c]]
            c = cha[c]
        return c

    theo_ten, theo_nd = collections.defaultdict(list), {}
    for c in par:
        kt = khoa(raw[c]["procedure_name"])
        theo_ten[kt].append(c)
        k = (kt, tuple(khoa(t) for _, t in flat_steps(par[c])))
        if k in theo_nd:
            cha[goc(c)] = goc(theo_nd[k])
        else:
            theo_nd[k] = c
    if EQ_THEM.exists():
        for nhom in read_json(EQ_THEM):
            nhom = [c for c in nhom if c in cha]
            for c in nhom[1:]:
                cha[goc(c)] = goc(nhom[0])
    lop = {c: goc(c) for c in par}
    thanh_vien = collections.defaultdict(set)
    for c, g in lop.items():
        thanh_vien[g].add(c)
    cung_ten = {}
    for ds in theo_ten.values():
        s = set(ds)
        for c in ds:
            cung_ten[c] = s | thanh_vien[lop[c]]
    return lop, cung_ten


# ------------------------------------------------------------------ chọn
def cmd_chon(a) -> None:
    rng = random.Random(a.seed)
    raw, par, groups = load_all()
    dem = DemToken(a.tokenizer, a.uoc_luong_token)

    def buoc_hoi_duoc(c):
        """Các bước có thể làm bước mục tiêu: đủ dài và không phải dòng tiêu đề ("Nộp hồ sơ TTHC:")."""
        return [n for n, t in flat_steps(par[c]) if len(t) >= BUOC_MIN_KY_TU and not t.endswith(":")]

    def ok(c):
        # Mọi kiểu tách bước (đánh số, gạch đầu dòng, đoạn văn, một bước) và mọi số bước đều được chọn.
        # Chỉ loại: thủ tục nhiều nhánh (số bước lặp lại giữa các nhánh nên nhãn "buoc" không xác định),
        # số bước không liền nhau (lỗi tách bước), không có bước nào hỏi được, và thủ tục quá dài.
        p = par[c]
        st = flat_steps(p)
        return (len(p["branches"]) == 1
                and [n for n, _ in st] == list(range(1, len(st) + 1))
                and bool(buoc_hoi_duoc(c))
                # riêng thủ tục đích không được chiếm quá nửa giới hạn token
                and dem.van_ban(ung_vien_text(c, raw, par)) <= a.max_tokens // 2)

    def pick(group, k):
        cand = list(group)
        rng.shuffle(cand)
        out = []
        for c in cand:
            if len(out) == k:
                break
            if ok(c):
                out.append(c)
        return out

    n_dev = max(1, round(a.n * 0.2))
    golds = [(c, "train") for c in pick(groups["train"], a.n - n_dev)] + [(c, "dev") for c in pick(groups["dev"], n_dev)]

    da_dung = collections.Counter()    # cân bằng bước mục tiêu, không dồn vào B1–B2
    kieu_tach, so_buoc, so_muc_tieu = collections.Counter(), collections.Counter(), collections.Counter()
    plan, batches = [], []
    for i, (g, split) in enumerate(golds):
        st = flat_steps(par[g])
        # Cân bằng theo vị trí tương đối (đầu, giữa, cuối), không theo số bước: đa số thủ tục chỉ có 2–3 bước,
        # cân bằng theo số bước sẽ dồn bước mục tiêu về bước cuối. Thủ tục một bước không tính vào cân bằng.
        def vi_tri(n):
            return "mot_buoc" if len(st) == 1 else "dau" if n == 1 else "cuoi" if n == len(st) else "giua"

        hoi_duoc = buoc_hoi_duoc(g)
        it_nhat = min(da_dung[vi_tri(n)] for n in hoi_duoc)
        buoc = rng.choice([n for n in hoi_duoc if da_dung[vi_tri(n)] == it_nhat])
        da_dung[vi_tri(buoc)] += 1
        so_muc_tieu[min(buoc, 5)] += 1
        kieu_tach[par[g]["strategy"]] += 1
        so_buoc[min(len(st), 10)] += 1
        kieu = rng.choice(["ngan", "ke_chuyen"])
        plan.append({"id": f"s{i:03d}", "split": split, "gold": g, "buoc": buoc, "kieu": kieu,
                     "kieu_tach": par[g]["strategy"], "so_buoc": len(st), "vi_tri": vi_tri(buoc)})
        # Gói cho LLM sinh: chỉ có thủ tục đích, KHÔNG có tên thủ tục nhiễu.
        batches.append({"id": f"s{i:03d}", "ma": g, "ten": squash(raw[g]["procedure_name"]),
                        "danh_muc": raw[g]["category_name"],
                        "cac_buoc": [{"so": n, "noi_dung": t} for n, t in st],
                        "buoc_muc_tieu": buoc, "kieu": kieu})
    a.pilot.mkdir(parents=True, exist_ok=True)
    (a.pilot / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    per = 10
    for b in range(0, len(batches), per):
        (a.pilot / f"gold_batch_{b // per}.json").write_text(
            json.dumps(batches[b:b + per], ensure_ascii=False, indent=1), encoding="utf-8")
    du = {k: sum(ok(c) for c in groups[k]) for k in ("train", "dev")}
    print(f"Đủ điều kiện làm đích: train {du['train']}/{len(groups['train'])}, dev {du['dev']}/{len(groups['dev'])}")
    print(f"Đã chọn {len(plan)} thủ tục ({sum(s == 'train' for _, s in golds)} train, {sum(s == 'dev' for _, s in golds)} dev); "
          f"{(len(batches) + per - 1) // per} lô trong {a.pilot}")
    print(f"  vị trí bước mục tiêu: {dict(da_dung)}; theo số bước (5 = B5 trở lên): {dict(sorted(so_muc_tieu.items()))}")
    print(f"  kiểu tách bước: {dict(kieu_tach)}; số bước của thủ tục (10 = từ 10 trở lên): {dict(sorted(so_buoc.items()))}")


# ------------------------------------------------------------------ luật L1
def kiem_l1(q: dict, ten: str | None) -> list[str]:
    cau = squash(q.get("cau_hoi"))
    loi = []
    if len(cau) < 15:
        loi.append("câu hỏi quá ngắn")
    m = RE_PHU_DINH.search(cau)
    if m:
        loi.append(f"có cụm phủ định loại trừ: '{m.group(0)}'")
    m = RE_SO_BUOC.search(cau)
    if m:
        loi.append(f"nhắc số bước: '{m.group(0)}'")
    m = RE_SO_HIEU.search(cau)
    if m:
        loi.append(f"có số hiệu văn bản: '{m.group(0)}'")
    if ten:
        tu_cau = " " + " ".join(syllables(cau)) + " "
        tu_ten = syllables(ten)
        for i in range(len(tu_ten) - 4):
            cum = " ".join(tu_ten[i:i + 5])
            if f" {cum} " in tu_cau:
                loi.append(f"có 5 chữ liên tiếp trùng tên thủ tục: '{cum}'")
                break
    # bằng chứng do LLM sinh khai báo (prompt 03) phải là chuỗi con của câu hỏi
    for k in ("bang_chung_facet", "cum_tu_buoc"):
        v = q.get(k)
        for cum in ([v] if isinstance(v, str) else v or []):
            if squash(cum) and squash(cum) not in cau:
                loi.append(f"{k} không nằm trong câu hỏi: '{squash(cum)[:50]}'")
    return loi


# ------------------------------------------------------------------ lắp
def cmd_lap(a) -> None:
    rng = random.Random(a.seed)
    raw, par, groups = load_all()
    dem = DemToken(a.tokenizer, a.uoc_luong_token)
    lop, cung_ten = xay_eq(raw, par)
    plan = read_json(a.pilot / "plan.json")
    qs = {}
    for f in sorted(a.pilot.glob("questions_batch_*.json")):
        for it in read_json(f):
            qs[it["id"]] = it
    ngoai = [it for f in sorted(a.pilot.glob("ngoai_pham_vi_*.json")) for it in read_json(f)]

    # --- lỗi cấu trúc: dừng hẳn, không ghi file
    loi = []
    thieu = [p["id"] for p in plan if p["id"] not in qs]
    if a.cho_phep_thieu and thieu:
        print(f"Bỏ qua {len(thieu)} mục chưa có câu hỏi (--cho-phep-thieu).")
        plan = [p for p in plan if p["id"] in qs]
    for p in plan:
        if p["id"] not in qs:
            loi.append(f"{p['id']}: thiếu câu hỏi")
        elif p["buoc"] not in {n for n, _ in flat_steps(par[p["gold"]])}:
            loi.append(f"{p['id']}: thủ tục đích không có bước {p['buoc']}")
    trung = [k for k, v in collections.Counter([p["id"] for p in plan] + [it["id"] for it in ngoai]).items() if v > 1]
    loi += [f"{k}: id bị trùng" for k in trung]
    loi += [f"{it['id']}: split phải là train hoặc dev" for it in ngoai if it.get("split", "train") not in ("train", "dev")]
    if loi:
        print("LỖI, không ghi file:\n" + "\n".join(" - " + x for x in loi))
        sys.exit(1)

    # --- L1: loại từng câu không đạt
    bi_loai = [{"id": i, "ly_do": ["chưa có câu hỏi"]} for i in thieu] if a.cho_phep_thieu else []
    muc = []
    for p in plan:
        l1 = kiem_l1(qs[p["id"]], raw[p["gold"]]["procedure_name"])
        if l1:
            bi_loai.append({"id": p["id"], "ly_do": l1})
        else:
            muc.append({"id": p["id"], "split": p["split"], "gold": p["gold"], "buoc": p["buoc"],
                        "cau": squash(qs[p["id"]]["cau_hoi"])})
    for it in ngoai:
        l1 = kiem_l1(it, None)
        if l1:
            bi_loai.append({"id": it["id"], "ly_do": l1})
        else:
            muc.append({"id": it["id"], "split": it.get("split", "train"), "gold": None, "buoc": None,
                        "cau": squash(it["cau_hoi"])})
    mo_dau = collections.Counter(" ".join(syllables(m["cau"])[:3]) for m in muc)
    for k, v in mo_dau.items():
        if v > 1:
            print(f"Cảnh báo: {v} câu cùng mở đầu bằng '{k}'")

    # --- chỉ mục: nhiễu chỉ lấy từ train; thủ tục đích của dev được thêm vào để chấm điểm
    pool = list(groups["train"])
    trong_pool = set(pool)
    index = pool + sorted({m["gold"] for m in muc if m["gold"] and m["gold"] not in trong_pool})
    vt = {c: i for i, c in enumerate(index)}
    ten = [squash(raw[c]["procedure_name"]) for c in index]
    bm_ten = BM25([tok_uni_bi(x) for x in ten])                                  # láng giềng theo tên (thay cho đồ thị S1)
    bm_q = BM25([tok_uni_bi(ten[i] + " . " + " ".join(t for _, t in flat_steps(par[c])))
                 for i, c in enumerate(index)])                                   # retriever chấm s(q, p)

    def xep(sc, cam):
        """Mã trong pool theo điểm giảm dần, bỏ mã bị cấm, mỗi lớp Eq chỉ một đại diện."""
        out, da_co = [], set()
        for j in sc.argsort()[::-1]:
            c = index[j]
            if c in trong_pool and c not in cam and lop[c] not in da_co:
                da_co.add(lop[c])
                out.append(c)
                if len(out) == SO_LANG_GIENG:
                    break
        return out

    for m in muc:
        m["sq"] = bm_q.scores(tok_uni_bi(m["cau"]))
        g = m["gold"]
        m["cam"] = (set(cung_ten[g]) | {g}) if g else set()
        m["top"] = xep(m["sq"], m["cam"])
        if g:
            sg = m["s_dich"] = float(m["sq"][vt[g]])
            m["hang"] = 1 + sum(1 for c in m["top"] if m["sq"][vt[c]] > sg)   # hạng của đích so với top của retriever
            gan_nhat = float(m["sq"][vt[m["top"][0]]]) if m["top"] else 0.0
            kc = (sg - gan_nhat) / sg if sg > 0 else -1.0
            m["tang"] = 0 if kc >= NGUONG_TANG[0] else (1 if kc >= NGUONG_TANG[1] else 2)
        else:
            m["tang"] = 1
        m["k"] = a.k or K_TANG[m["tang"]]

    # --- chọn kiểu mẫu, theo từng split để split nào cũng có mẫu không có đáp án
    for split in ("train", "dev"):
        co_dich = [m for m in muc if m["split"] == split and m["gold"]]
        sot = [m for m in co_dich if m["hang"] > K_TANG[-1]]
        chon_sot = rng.sample(sot, min(len(sot), round(len(co_dich) * TI_LE_BO_SOT)))
        id_sot = {m["id"] for m in chon_sot}
        con = [m for m in co_dich if m["id"] not in id_sot]
        chon_dich = rng.sample(con, min(len(con), max(1, round(len(co_dich) * TI_LE_BO_DICH)))) if con else []
        id_dich = {m["id"] for m in chon_dich}
        for m in co_dich:
            m["loai"] = "retriever_bo_sot" if m["id"] in id_sot else "bo_dich" if m["id"] in id_dich else "co_dap_an"
    for m in muc:
        if not m["gold"]:
            m["loai"] = "ngoai_pham_vi"

    def chon_nhieu(m):
        """Trả về (nhiễu theo thứ tự ưu tiên giữ lại, nhiễu dễ hoặc None)."""
        g, k, sq = m["gold"], m["k"], m["sq"]
        if m["loai"] in ("retriever_bo_sot", "ngoai_pham_vi"):
            return m["top"][:k], None                                            # đúng thứ retriever trả về
        sg = m["s_dich"]
        lang_gieng = xep(bm_ten.scores(tok_uni_bi(squash(raw[g]["procedure_name"]))), m["cam"])
        nguon = list(dict.fromkeys(lang_gieng + m["top"]))
        loc = [c for c in nguon if sq[vt[c]] <= TAU * sg] or lang_gieng          # (a) bỏ nhiễu nghi là đáp án đúng khác
        can = k - 1 - (0 if m["loai"] == "bo_dich" else 1)                       # trừ nhiễu dễ, trừ đích nếu có
        chon, da_co = [], {lop[g]}
        con = [c for c in loc if lop[c] not in da_co]
        while con and len(chon) < can:                                           # (b) lấy mẫu quanh điểm của đích
            w = [math.exp(-SIMANS_A * (((sq[vt[c]] - sg) / sg if sg > 0 else 0.0) - SIMANS_B) ** 2) for c in con]
            c = rng.choices(con, weights=w)[0]
            chon.append(c)
            da_co.add(lop[c])
            con = [x for x in con if lop[x] not in da_co]
        chon.sort(key=lambda c: -sq[vt[c]])
        de = [c for c in rng.sample(pool, min(len(pool), 60))
              if c not in m["cam"] and lop[c] not in da_co
              and raw[c]["category_name"] != raw[g]["category_name"]][:1]
        return chon, (de[0] if de else None)

    out, qua_dai, da_bot = {"train": [], "dev": []}, [], 0
    for m in muc:
        g, co_dich = m["gold"], m["loai"] == "co_dap_an"
        nhieu, de = chon_nhieu(m)
        ans = {"hanh_dong": "tra_loi", "ma": g, "buoc": m["buoc"]} if co_dich else TU_CHOI
        k_dau = len(nhieu) + (de is not None) + co_dich
        while True:
            cands = nhieu + ([de] if de else []) + ([g] if co_dich else [])
            n_tok = dem.mau(messages(m["cau"], cands, ans, raw, par))
            if n_tok <= a.max_tokens or len(cands) <= K_MIN:
                break
            if de:                                 # quá dài: bớt nhiễu dễ trước, rồi nhiễu điểm thấp nhất;
                de = None                          # không bao giờ cắt nội dung bước
            else:
                nhieu = nhieu[:-1]
        if n_tok > a.max_tokens:
            qua_dai.append({"id": m["id"], "ly_do": [f"vẫn {n_tok} token với {len(cands)} ứng viên (giới hạn {a.max_tokens})"]})
            continue
        da_bot += len(cands) < k_dau
        # nhãn phải hợp lệ
        if co_dich:
            assert cands.count(g) == 1 and not (set(cands) & (m["cam"] - {g})), m["id"]
        else:
            assert not (set(cands) & m["cam"]), m["id"]
        assert len({lop[c] for c in cands}) == len(cands), m["id"]
        rng.shuffle(cands)
        msgs = messages(m["cau"], cands, ans, raw, par)
        can_duyet = (not co_dich) and (m["split"] != "train" or m["loai"] != "ngoai_pham_vi"
                                       or rng.random() < TI_LE_DUYET_NGAU_NHIEN)
        meta = {"loai": m["loai"], "dich": g, "buoc_dich": m["buoc"], "k": len(cands), "k_du_kien": k_dau,
                "tang_do_kho": ("de", "vua", "kho")[m["tang"]], "hang_retriever_cua_dich": m.get("hang"),
                "nhieu_de": de, "so_token": n_tok, "can_nguoi_duyet": can_duyet}
        out[m["split"]].append({"id": m["id"], "messages": msgs, "meta": meta})

    for k, v in out.items():
        (a.pilot / f"{k}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in v), encoding="utf-8")
    (a.pilot / "l1_loai.json").write_text(json.dumps(bi_loai + qua_dai, ensure_ascii=False, indent=1), encoding="utf-8")

    tat_ca = out["train"] + out["dev"]
    print(f"Đã ghi train={len(out['train'])}, dev={len(out['dev'])} vào {a.pilot}")
    for k, v in out.items():
        print(f"  {k}: {dict(collections.Counter(x['meta']['loai'] for x in v))}")
    if tat_ca:
        tk = sorted(x["meta"]["so_token"] for x in tat_ca)
        print(f"  token mỗi mẫu min/trung vị/max = {tk[0]:,}/{tk[len(tk) // 2]:,}/{tk[-1]:,} (giới hạn {a.max_tokens:,}); "
              f"số ứng viên: {dict(sorted(collections.Counter(x['meta']['k'] for x in tat_ca).items()))}")
        print(f"  bớt ứng viên vì quá dài: {da_bot} mẫu; cần người duyệt: {sum(x['meta']['can_nguoi_duyet'] for x in tat_ca)} mẫu")
    print(f"  bị loại: {len(bi_loai)} câu không qua L1 hoặc chưa có câu hỏi, {len(qua_dai)} mẫu quá dài (xem l1_loai.json)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["chon", "lap"])
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--pilot", type=Path, default=PILOT, help="thư mục chứa plan, câu hỏi và nơi ghi kết quả")
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="giới hạn token của cả mẫu")
    ap.add_argument("--tokenizer", default=TOKENIZER)
    ap.add_argument("--uoc-luong-token", action="store_true", help="không nạp tokenizer, ước lượng theo số ký tự")
    ap.add_argument("--cho-phep-thieu", action="store_true", help="lap: bỏ qua mục chưa có câu hỏi thay vì dừng")
    ap.add_argument("--k", type=int, default=0, help="cố định số ứng viên; 0 = theo tầng độ khó")
    a = ap.parse_args()
    cmd_chon(a) if a.stage == "chon" else cmd_lap(a)
