"""Baseline truy hồi thủ tục bằng BM25 (tự cài, chỉ dùng numpy + thư viện chuẩn).

Chạy:  python -I -X utf8 scripts/baseline_bm25.py
Đầu ra: data/processed/baseline_bm25_results.json (số liệu thô, tái lặp được)

Không gọi mạng. Dữ liệu đọc từ data/raw/ (coi là không tin cậy: chỉ json.loads, không eval).
Truy vấn chỉ dùng trường `question`; nhãn lấy từ `procedure_id` (== formality_id của kho).
"""
import argparse
import collections
import json
import math
import random
import re
import unicodedata
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "baseline_bm25_results.json"

KS = (1, 5, 10, 20)
K1, B = 1.2, 0.75  # mặc định phổ biến, KHÔNG tinh chỉnh trên 81 câu để tránh overfit
STEP_CHARS, PROFILE_CHARS = 1200, 600  # "rút gọn" cho biểu diễn (c)


# ---------------------------------------------------------------- dữ liệu
def load_jsonl(path):
    with open(path, encoding="utf8") as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------------------------------------------------------------- token hóa
_PUNCT = re.compile(r"[^\w\s]|_", re.UNICODE)


def syllables(text):
    """Chữ thường, NFC, bỏ dấu câu, tách theo khoảng trắng (mỗi token = 1 âm tiết)."""
    text = unicodedata.normalize("NFC", text).lower()
    return _PUNCT.sub(" ", text).split()


def tok_uni(text):
    return syllables(text)


def tok_uni_bi(text):
    s = syllables(text)
    return s + [a + "_" + b for a, b in zip(s, s[1:])]


TOKENIZERS = {"uni": tok_uni, "uni+bi": tok_uni_bi}


# ---------------------------------------------------------------- biểu diễn tài liệu
def clip(text, n):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text[:n]


def doc_repr(p, kind):
    name = p.get("procedure_name") or ""
    if kind == "a_name":
        return name
    if kind == "b_name_cat":
        return name + " . " + (p.get("category_name") or "")
    if kind == "c_name_steps_profile":
        return " . ".join([name, clip(p.get("execution_steps"), STEP_CHARS),
                           clip(p.get("profile_components"), PROFILE_CHARS)])
    raise ValueError(kind)


REPRS = ["a_name", "b_name_cat", "c_name_steps_profile"]


# ---------------------------------------------------------------- BM25
class BM25:
    def __init__(self, docs_tokens, k1=K1, b=B):
        self.k1, self.b = k1, b
        self.N = len(docs_tokens)
        self.dl = np.array([len(d) for d in docs_tokens], dtype=np.float64)
        self.avgdl = self.dl.mean()
        self.post = collections.defaultdict(list)  # term -> [(doc, tf)]
        for i, d in enumerate(docs_tokens):
            for t, c in collections.Counter(d).items():
                self.post[t].append((i, c))
        self.idf = {t: math.log(1 + (self.N - len(v) + 0.5) / (len(v) + 0.5)) for t, v in self.post.items()}
        self.post = {t: (np.array([i for i, _ in v]), np.array([c for _, c in v], dtype=np.float64))
                     for t, v in self.post.items()}

    def scores(self, q_tokens):
        s = np.zeros(self.N)
        for t in set(q_tokens):  # mỗi từ truy vấn tính một lần
            if t not in self.post:
                continue
            idx, tf = self.post[t]
            norm = self.k1 * (1 - self.b + self.b * self.dl[idx] / self.avgdl)
            s[idx] += self.idf[t] * tf * (self.k1 + 1) / (tf + norm)
        return s


def rank_of(scores, gold_idx):
    """Hạng (1-based) của gold; hòa điểm xử lý bi quan nhất không cần: dùng thứ tự ổn định theo chỉ số."""
    g = scores[gold_idx]
    return int((scores > g).sum() + ((scores == g) & (np.arange(len(scores)) < gold_idx)).sum()) + 1


# ---------------------------------------------------------------- chỉ số
def metrics(ranks):
    r = np.array(ranks)
    out = {f"R@{k}": float((r <= k).mean()) for k in KS}
    out["MRR"] = float((1.0 / r).mean())  # MRR không cắt (toàn kho)
    out["n"] = int(len(r))
    return out


def bootstrap_ci(ranks, k, n_boot=10000, seed=0):
    rng = np.random.default_rng(seed)
    hit = (np.array(ranks) <= k).astype(float)
    m = rng.choice(hit, size=(n_boot, len(hit)), replace=True).mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def group_of(qt):
    return "aspect_*" if qt.startswith("aspect_") else qt


# ---------------------------------------------------------------- tên trùng / gần trùng
def norm_name(s):
    s = unicodedata.normalize("NFC", s).lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s.strip(" .;:-")


def strip_paren(s):
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", s)).strip(" .;:-")


def dup_stats(P):
    def groups(keyf):
        g = collections.defaultdict(list)
        for i, p in enumerate(P):
            g[keyf(p["procedure_name"])].append(i)
        return {k: v for k, v in g.items() if len(v) > 1}

    res = {}
    for name, f in [("exact", lambda s: s), ("norm", norm_name),
                    ("norm_no_paren", lambda s: strip_paren(norm_name(s)))]:
        g = groups(f)
        res[name] = {"groups": len(g), "procedures": sum(len(v) for v in g.values()),
                     "max_group": max((len(v) for v in g.values()), default=0), "_g": g}
    # gần trùng: Jaccard trên tập âm tiết >= 0.9 (hai tên khác nhau sau chuẩn hóa)
    sets = [frozenset(syllables(strip_paren(p["procedure_name"]))) for p in P]
    inv = collections.defaultdict(list)
    for i, s in enumerate(sets):
        for t in s:
            inv[t].append(i)
    pairs = set()
    for i, s in enumerate(sets):
        if not s:
            continue
        cand = collections.Counter()
        for t in s:
            if len(inv[t]) < 600:  # bỏ từ quá phổ biến để nhanh; ứng viên vẫn bao phủ do cần >=90% giao
                for j in inv[t]:
                    if j > i:
                        cand[j] += 1
        for j, c in cand.items():
            if len(s & sets[j]) / len(s | sets[j]) >= 0.9:
                pairs.add((i, j))
    # thành phần liên thông
    parent = list(range(len(P)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, j in pairs:
        parent[find(i)] = find(j)
    comp = collections.defaultdict(list)
    for i in range(len(P)):
        comp[find(i)].append(i)
    comp = {k: v for k, v in comp.items() if len(v) > 1}
    res["near_jaccard90"] = {"groups": len(comp), "procedures": sum(len(v) for v in comp.values()),
                             "max_group": max((len(v) for v in comp.values()), default=0),
                             "pairs": len(pairs), "_g": {str(k): v for k, v in comp.items()}}
    return res


# ---------------------------------------------------------------- chính
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-fail-print", type=int, default=0)
    args = ap.parse_args()

    P = load_jsonl(RAW / "procedures.jsonl")
    E = load_jsonl(RAW / "eval_preview_100.jsonl")
    fid2i = {p["formality_id"]: i for i, p in enumerate(P)}
    matched = [e for e in E if e["procedure_id"] in fid2i]
    unmatched = [e for e in E if e["procedure_id"] not in fid2i]
    assert len(matched) == 81 and len(unmatched) == 19, (len(matched), len(unmatched))
    # gold theo mã thủ tục phải cùng trỏ một bản ghi
    code2i = {p["code"]: i for i, p in enumerate(P)}
    assert all(code2i[e["primary_ma_thu_tuc"]] == fid2i[e["procedure_id"]] for e in matched)

    results = {"config": {"k1": K1, "b": B, "step_chars": STEP_CHARS, "profile_chars": PROFILE_CHARS,
                          "n_docs": len(P), "n_eval_total": len(E), "n_matched": len(matched)},
               "runs": {}}
    per_query = {}
    all_scores = {}
    for rep in REPRS:
        texts = [doc_repr(p, rep) for p in P]
        for tk_name, tk in TOKENIZERS.items():
            bm = BM25([tk(t) for t in texts])
            ranks, tops, sc = [], [], []
            for e in matched:
                s = bm.scores(tk(e["question"]))
                sc.append(s)
                ranks.append(rank_of(s, fid2i[e["procedure_id"]]))
                tops.append([int(i) for i in np.argsort(-s, kind="stable")[:5]])
            key = f"{rep}|{tk_name}"
            by_type = {}
            for g in sorted({group_of(e["q_type"]) for e in matched}):
                rr = [r for r, e in zip(ranks, matched) if group_of(e["q_type"]) == g]
                by_type[g] = metrics(rr)
            lo, hi = bootstrap_ci(ranks, 10)
            res = {"overall": metrics(ranks), "by_type": by_type, "R@10_ci95": [lo, hi],
                   "R@1_ci95": list(bootstrap_ci(ranks, 1)), "R@20_ci95": list(bootstrap_ci(ranks, 20))}
            results["runs"][key] = res
            per_query[key] = {"ranks": ranks, "tops": tops}
            all_scores[key] = sc

    # cấu hình tốt nhất theo MRR (chỉ để chọn mẫu phân tích lỗi; không dùng làm ước lượng "không thiên lệch")
    best = max(results["runs"], key=lambda k: results["runs"][k]["overall"]["MRR"])
    results["best_by_mrr"] = best

    # bootstrap cặp: khác biệt R@10 giữa các cấu hình chính (c|uni+bi so với a|uni+bi)
    def paired(k1_, k2_, k=10, n_boot=10000, seed=1):
        a = (np.array(per_query[k1_]["ranks"]) <= k).astype(float)
        b = (np.array(per_query[k2_]["ranks"]) <= k).astype(float)
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, len(a), size=(n_boot, len(a)))
        d = (a[idx] - b[idx]).mean(axis=1)
        return float((a - b).mean()), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))
    results["paired_R@10"] = {
        "c_uni+bi - a_uni+bi": paired("c_name_steps_profile|uni+bi", "a_name|uni+bi"),
        "uni+bi - uni (name)": paired("a_name|uni+bi", "a_name|uni"),
        "uni+bi - uni (c)": paired("c_name_steps_profile|uni+bi", "c_name_steps_profile|uni"),
    }

    # THÍ NGHIỆM PHỤ (thăm dò, không phải baseline chính): hợp nhất hạng RRF (k=60) của a|uni+bi và c|uni+bi
    def rrf_ranks(keys, kk=60):
        out = []
        for qi, e in enumerate(matched):
            fused = np.zeros(len(P))
            for key in keys:
                order = np.argsort(-all_scores[key][qi], kind="stable")
                pos = np.empty(len(P))
                pos[order] = np.arange(1, len(P) + 1)
                fused += 1.0 / (kk + pos)
            out.append(rank_of(fused, fid2i[e["procedure_id"]]))
        return out
    fr = rrf_ranks(["a_name|uni+bi", "c_name_steps_profile|uni+bi"])
    results["rrf_a_c_unibi"] = {"overall": metrics(fr), "R@10_ci95": list(bootstrap_ci(fr, 10)),
                                "by_type": {g: metrics([r for r, e in zip(fr, matched) if group_of(e["q_type"]) == g])
                                            for g in sorted({group_of(e["q_type"]) for e in matched})}}
    ra, rc = per_query["a_name|uni+bi"]["ranks"], per_query["c_name_steps_profile|uni+bi"]["ranks"]
    results["oracle_a_or_c_R@10"] = float(np.mean([(x <= 10) or (y <= 10) for x, y in zip(ra, rc)]))

    # phân tích lỗi trên cấu hình tốt nhất
    pq = per_query[best]
    fails = [i for i, r in enumerate(pq["ranks"]) if r > 10]
    results["n_fail_R@10_best"] = len(fails)
    results["fails_by_type_best"] = dict(collections.Counter(group_of(matched[i]["q_type"]) for i in fails))
    results["fails_by_type_all_configs"] = {
        k: sum(1 for r in v["ranks"] if r > 10) for k, v in per_query.items()}

    # gold có "cặp sinh đôi" (tên chuẩn hóa trùng / trùng sau bỏ ngoặc / gần trùng) trong kho?
    dups = dup_stats(P)
    twin = {}
    for name in ("exact", "norm", "norm_no_paren", "near_jaccard90"):
        member = {i for v in dups[name]["_g"].values() for i in v}
        twin[name] = sum(1 for e in matched if fid2i[e["procedure_id"]] in member)
    results["gold_with_twin_in_kho"] = twin
    # trong các câu trượt R@10: top-5 có chứa twin của gold không?
    def group_index(name):
        m = {}
        for gk, v in dups[name]["_g"].items():
            for i in v:
                m[i] = gk
        return m
    gi = group_index("norm_no_paren")
    gi2 = group_index("near_jaccard90")
    n_fail_twin_top = 0
    for i in fails:
        g = fid2i[matched[i]["procedure_id"]]
        for name_map in (gi, gi2):
            if g in name_map and any(t != g and name_map.get(t) == name_map[g] for t in pq["tops"][i]):
                n_fail_twin_top += 1
                break
    results["fails_with_twin_in_top5"] = n_fail_twin_top
    # trong các câu trượt R@1 (cấu hình tốt nhất): top-1 có phải "anh em" của gold (cùng nhóm bỏ-ngoặc hoặc gần trùng) không?
    miss1 = [i for i, r in enumerate(pq["ranks"]) if r > 1]
    tw1 = 0
    for i in miss1:
        g, t = fid2i[matched[i]["procedure_id"]], pq["tops"][i][0]
        if any(m.get(g) is not None and m.get(g) == m.get(t) for m in (gi, gi2)):
            tw1 += 1
    results["r1_miss_best"] = {"n_miss": len(miss1), "top1_is_twin_of_gold": tw1}
    results["dup_stats"] = {k: {kk: vv for kk, vv in v.items() if kk != "_g"} for k, v in dups.items()}
    results["dup_examples"] = {
        "norm_no_paren": [[P[i]["procedure_name"] for i in v][:4] for v in list(dups["norm_no_paren"]["_g"].values())[:8]],
        "exact": [[P[i]["procedure_name"] for i in v][:3] for v in list(dups["exact"]["_g"].values())[:9]],
    }

    # 19 câu không có trong kho: tên gold có xuất hiện (chuẩn hóa) trong kho? top-1 BM25 là gì
    norm2i = collections.defaultdict(list)
    for i, p in enumerate(P):
        norm2i[strip_paren(norm_name(p["procedure_name"]))].append(i)
    tk = tok_uni_bi
    bm_name = BM25([tk(doc_repr(p, "a_name")) for p in P])
    um = []
    for e in unmatched:
        s = bm_name.scores(tk(e["question"]))
        top = int(np.argmax(s))
        um.append({"id": e["id"], "q_type": e["q_type"], "ten": e["ten"],
                   "name_in_kho_after_norm": strip_paren(norm_name(e["ten"])) in norm2i,
                   "top1_name": P[top]["procedure_name"]})
    results["unmatched"] = {"n": len(um), "name_in_kho": sum(u["name_in_kho_after_norm"] for u in um),
                            "by_type": dict(collections.Counter(group_of(e["q_type"]) for e in unmatched)),
                            "items": um}

    # dữ liệu lỗi cho phân loại thủ công (sắp theo id để tái lặp)
    fail_items = []
    for i in fails:
        e = matched[i]
        fail_items.append({"id": e["id"], "q_type": e["q_type"], "question": e["question"],
                           "gold_name": P[fid2i[e["procedure_id"]]]["procedure_name"],
                           "gold_category": P[fid2i[e["procedure_id"]]]["category_name"],
                           "gold_rank": pq["ranks"][i],
                           "top3": [P[j]["procedure_name"] for j in pq["tops"][i][:3]]})
    fail_items.sort(key=lambda x: x["id"])
    results["fail_items_best"] = fail_items
    # hợp các câu trượt R@10 ở BẤT KỲ cấu hình nào (để đủ mẫu phân tích lỗi); sắp theo số cấu hình trượt giảm dần
    union = []
    for i, e in enumerate(matched):
        rk = {k: per_query[k]["ranks"][i] for k in per_query}
        nf = sum(1 for r in rk.values() if r > 10)
        if nf:
            union.append({"id": e["id"], "q_type": e["q_type"], "question": e["question"],
                          "gold_name": P[fid2i[e["procedure_id"]]]["procedure_name"],
                          "gold_category": P[fid2i[e["procedure_id"]]]["category_name"],
                          "n_configs_failed": nf, "gold_rank_by_config": rk,
                          "top3_best": [P[j]["procedure_name"] for j in pq["tops"][i][:3]],
                          "top3_c_unibi": [P[j]["procedure_name"] for j in per_query["c_name_steps_profile|uni+bi"]["tops"][i][:3]],
                          "top3_a_unibi": [P[j]["procedure_name"] for j in per_query["a_name|uni+bi"]["tops"][i][:3]]})
    union.sort(key=lambda x: (-x["n_configs_failed"], x["id"]))
    results["fail_union_n"] = len(union)
    results["fail_items_union"] = union
    results["ranks_best"] = {matched[i]["id"]: pq["ranks"][i] for i in range(len(matched))}
    results["q_type_counts_matched"] = dict(collections.Counter(e["q_type"] for e in matched))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)

    # in tóm tắt
    print(f"best by MRR: {best}")
    for k, v in results["runs"].items():
        o = v["overall"]
        print(f"{k:34s} " + " ".join(f"{m}={o[m]:.3f}" for m in ("R@1", "R@5", "R@10", "R@20", "MRR"))
              + f"  R@10 CI95=[{v['R@10_ci95'][0]:.3f},{v['R@10_ci95'][1]:.3f}]")
    print("paired R@10:", results["paired_R@10"])
    print("RRF a+c:", results["rrf_a_c_unibi"]["overall"], results["rrf_a_c_unibi"]["R@10_ci95"], "oracle", results["oracle_a_or_c_R@10"])
    print("fails best:", len(fails), results["fails_by_type_best"], "with twin in top5:", n_fail_twin_top)
    print("r1_miss_best:", results["r1_miss_best"])
    print("dup:", results["dup_stats"])
    print("gold with twin:", twin)
    print("unmatched in kho by name:", results["unmatched"]["name_in_kho"], "/", len(um))
    print(f"Đã ghi {OUT}")


if __name__ == "__main__":
    main()
