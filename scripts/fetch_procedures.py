"""Tải config `procedures` của tmquan/dichvucong-gov-vn qua datasets-server (phân trang).

Dùng khi huggingface.co chặn tải trực tiếp (429). Kết quả: data/raw/procedures.jsonl
Chạy: python -I -X utf8 scripts/fetch_procedures.py
"""
import json, sys, time, urllib.request, urllib.parse
from pathlib import Path

DATASET, CONFIG, SPLIT, PAGE = "tmquan/dichvucong-gov-vn", "procedures", "train", 100
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "procedures.jsonl"


def get(offset: int) -> dict:
    q = urllib.parse.urlencode(dict(dataset=DATASET, config=CONFIG, split=SPLIT, offset=offset, length=PAGE))
    url = f"https://datasets-server.huggingface.co/rows?{q}"
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "dvc-research/0.1"}), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # 429/5xx: lùi dần
            wait = 2 ** attempt
            print(f"  offset={offset} lỗi {e!r}, thử lại sau {wait}s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"Không lấy được offset={offset}")


def main() -> None:
    first = get(0)
    total = first["num_rows_total"]
    rows = [r["row"] for r in first["rows"]]
    for off in range(PAGE, total, PAGE):
        rows += [r["row"] for r in get(off)["rows"]]
        time.sleep(0.3)
    assert len(rows) == total, (len(rows), total)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Đã ghi {len(rows)} dòng -> {OUT}")


if __name__ == "__main__":
    main()
