"""Chia train/dev/test theo THỦ TỤC (không theo câu hỏi) và loại mọi thủ tục có trong bộ eval.

Đầu vào : data/raw/procedures.jsonl, data/raw/eval_*.jsonl (cột procedure_id / primary_ma_thu_tuc)
Đầu ra  : data/processed/split.json  {train:[formality_id], dev:[...], eval_heldout:[...]}
Chạy    : python -I -X utf8 scripts/split_by_procedure.py
Lưu ý   : hiện chỉ có 100 dòng xem trước của dvc-arc-eval; khi có đủ file eval, đặt vào data/raw/eval_*.jsonl rồi chạy lại.
"""
import collections, glob, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED, DEV_FRAC = 42, 0.05

procs = [json.loads(l) for l in (ROOT / "data/raw/procedures.jsonl").open(encoding="utf-8")]
by_id = {p["formality_id"]: p for p in procs}
by_code = {p["code"]: p for p in procs}

held, missing = set(), 0
for fp in glob.glob(str(ROOT / "data/raw/eval_*.jsonl")):
    for l in open(fp, encoding="utf-8"):
        r = json.loads(l)
        for pid in [r.get("procedure_id"), *(r.get("gold_ma_thu_tuc") or [])]:
            p = by_id.get(pid) or by_code.get(pid)
            if p: held.add(p["formality_id"])
            elif pid: missing += 1

rest = [p for p in procs if p["formality_id"] not in held]
rng = random.Random(SEED)
groups = collections.defaultdict(list)          # chia dev theo lĩnh vực để dev không lệch
for p in rest: groups[p["category_name"]].append(p["formality_id"])
dev, train = [], []
for ids in groups.values():
    rng.shuffle(ids)
    k = max(1, round(len(ids) * DEV_FRAC)) if len(ids) >= 10 else 0
    dev += ids[:k]; train += ids[k:]

out = {"seed": SEED, "train": sorted(train), "dev": sorted(dev), "eval_heldout": sorted(held)}
(ROOT / "data/processed/split.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print(f"train {len(train)} | dev {len(dev)} | eval_heldout {len(held)} | id eval không khớp kho: {missing}")
