"""Dense baseline (thử đúng MỘT lần, timeout ngắn). Chạy: python -I -X utf8 scripts/dense_baseline.py

Mô hình: intfloat/multilingual-e5-small (định dạng safetensors, không trust_remote_code).
Không dùng token HF, không tạo tài khoản. Nếu tải lỗi (429/timeout/offline) thì ghi trạng thái và thoát, KHÔNG thử lại.
Kết quả ghi vào data/processed/baseline_dense_results.json
"""
import json
import os
import re
import sys
import time
from pathlib import Path

# timeout ngắn, không telemetry, KHÔNG đọc token cục bộ
os.environ["HF_HUB_ETAG_TIMEOUT"] = "10"
os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] = "20"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "processed" / "baseline_dense_results.json"
MODEL = "intfloat/multilingual-e5-small"


def write(d):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(d, ensure_ascii=False, indent=1)[:1500])


def main():
    t0 = time.time()
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(MODEL, device="cuda", trust_remote_code=False)
    except Exception as ex:  # một lần duy nhất, không retry
        write({"model": MODEL, "status": "khong_chay_duoc", "elapsed_s": round(time.time() - t0, 1),
               "error_type": type(ex).__name__, "error": str(ex)[:600]})
        return 0
    import numpy as np
    P = [json.loads(l) for l in open(ROOT / "data/raw/procedures.jsonl", encoding="utf8")]
    E = [json.loads(l) for l in open(ROOT / "data/raw/eval_preview_100.jsonl", encoding="utf8")]
    fid2i = {p["formality_id"]: i for i, p in enumerate(P)}
    matched = [e for e in E if e["procedure_id"] in fid2i]

    def clip(t, n):
        return re.sub(r"\s+", " ", t or "").strip()[:n]
    reps = {"a_name": lambda p: p["procedure_name"],
            "c_name_steps_profile": lambda p: " . ".join([p["procedure_name"], clip(p["execution_steps"], 1200),
                                                         clip(p["profile_components"], 600)])}
    model.max_seq_length = 384
    q = model.encode(["query: " + e["question"] for e in matched], normalize_embeddings=True, batch_size=32)
    res = {"model": MODEL, "status": "chay_duoc", "runs": {}}
    for name, f in reps.items():
        D = model.encode(["passage: " + f(p) for p in P], normalize_embeddings=True, batch_size=32)
        S = q @ D.T
        ranks = []
        for qi, e in enumerate(matched):
            g = fid2i[e["procedure_id"]]
            ranks.append(int((S[qi] > S[qi, g]).sum()) + 1)
        r = np.array(ranks)
        res["runs"][name] = {**{f"R@{k}": float((r <= k).mean()) for k in (1, 5, 10, 20)}, "MRR": float((1 / r).mean()),
                             "n": len(r)}
    res["elapsed_s"] = round(time.time() - t0, 1)
    write(res)
    return 0


sys.exit(main())
