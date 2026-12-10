"""Tách `execution_steps` thành danh sách bước có cấu trúc, chia theo nhánh "Trường hợp".

Chiến lược: numbered ("Bước N") -> bullet (-, +, a), 1.) -> paragraph (mỗi dòng) -> single.
Ra: data/processed/procedures_steps.jsonl + báo cáo thống kê.
Chạy: python -I -X utf8 scripts/parse_steps.py
"""
import collections
import json
import re
import statistics
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/raw/procedures.jsonl"
OUT = ROOT / "data/processed/procedures_steps.jsonl"

# "Bước N" ở đầu dòng (cho phép tiền tố gạch / số mục như "2.1.1.")
# hoặc giữa dòng nhưng bắt buộc có dấu ":" để tránh nhầm với câu tham chiếu "theo Bước 2".
NUMBERED = re.compile(
    r"(?im)(?:^[ \t]*(?:[-+•*][ \t]*)*(?:\d+(?:\.\d+)*\.?[ \t]+)?(?:\*\*)?Bước[ \t]*(\d+)[ \t]*[:.\-–)]?[ \t]*"
    r"|(?<=[\s;.,])Bước[ \t]*(\d+)[ \t]*:[ \t]*)"
)
BULLET = re.compile(r"(?m)^[ \t]*(?:[-+•][ \t]+|\d{1,2}[.)][ \t]+|[a-zđ][.)][ \t]+)")
BRANCH_HINT = re.compile(r"(?i)trường hợp|đối với|^\*")
MAX_LABEL = 300


def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "").replace("\r", "")
    return re.sub(r"[ \t ]+", " ", s).strip()


def join(lines) -> str:  # nối dòng bị ngắt giữa câu (trích từ PDF)
    return re.sub(r"\s*\n\s*", " ", "\n".join(lines)).strip()


def as_label(s: str) -> str:
    s = s.strip(" *:-\n")
    return s if BRANCH_HINT.search(s) and len(s) <= MAX_LABEL else ""


def split_label(body: str):
    """Tách nhãn nhánh (dòng cuối, hoặc câu cuối cùng dòng) ở cuối thân bước, trước 'Bước 1' của nhánh kế."""
    head, sep, last = body.rpartition("\n")
    if sep and as_label(last):
        return head, as_label(last)
    head, sep, tail = body.rpartition(". ")
    if sep and as_label(tail):
        return head + ".", as_label(tail)
    if not sep and as_label(body):  # cả thân chỉ là nhãn
        return "", as_label(body)
    return body, ""


def parse_numbered(text: str, ms) -> dict:
    num = lambda m: int(m.group(1) or m.group(2))
    pre = text[: ms[0].start()].strip()
    label = as_label(pre.rpartition("\n")[2]) if pre else ""
    branches, cur = [], None
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        body, next_label = text[m.end():end], ""
        if i + 1 < len(ms) and num(ms[i + 1]) <= num(m):  # bước kế bắt đầu nhánh mới
            body, next_label = split_label(body)
        if cur is None or num(m) <= cur["steps"][-1]["number"]:
            cur = {"label": label, "steps": []}
            branches.append(cur)
        cur["steps"].append({"number": num(m), "text": join([body])})
        label = next_label
    return {"strategy": "numbered", "branches": branches,
            "starts_at_1": branches[0]["steps"][0]["number"] == 1}


def parse(text: str) -> dict:
    text = norm(text)
    ms = list(NUMBERED.finditer(text))
    if ms:
        return parse_numbered(text, ms)
    lines = [l for l in text.split("\n") if l.strip()]
    if sum(1 for l in lines if BULLET.match(l)) >= 2:
        steps, cur = [], None
        for l in lines:
            if BULLET.match(l) or cur is None:
                cur = [BULLET.sub("", l, 1)]
                steps.append(cur)
            else:
                cur.append(l)
        strategy = "bullet"
    elif len(lines) >= 2:
        steps, strategy = [[l] for l in lines], "paragraph"
    else:
        steps, strategy = ([lines] if lines else []), "single"
    return {"strategy": strategy, "starts_at_1": True,
            "branches": [{"label": "", "steps": [{"number": i + 1, "text": join(x)} for i, x in enumerate(steps)]}]}


def main() -> None:
    rows = [json.loads(l) for l in SRC.open(encoding="utf-8")]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    stat, sizes = collections.Counter(), collections.defaultdict(list)
    multi, no_start1, labeled = [], [], 0
    with OUT.open("w", encoding="utf-8") as f:
        for r in rows:
            p = parse(r["execution_steps"])
            n = sum(len(b["steps"]) for b in p["branches"])
            stat[p["strategy"]] += 1
            sizes[p["strategy"]].append(n)
            if len(p["branches"]) > 1:
                multi.append(r["code"])
                labeled += sum(1 for b in p["branches"] if b["label"])
            if p["strategy"] == "numbered" and not p["starts_at_1"]:
                no_start1.append(r["code"])
            f.write(json.dumps({"code": r["code"], "formality_id": r["formality_id"],
                                "procedure_name": r["procedure_name"], **p}, ensure_ascii=False) + "\n")
    n = len(rows)
    print(f"Tổng {n} thủ tục")
    for k, v in stat.most_common():
        print(f"  {k:10} {v:5} ({v/n:.0%})  số bước: median {statistics.median(sizes[k])}, max {max(sizes[k])}")
    print(f"  nhiều nhánh: {len(multi)} thủ tục; có nhãn nhánh: {labeled} nhánh; ví dụ {multi[:4]}")
    print(f"  numbered nhưng không bắt đầu từ Bước 1: {len(no_start1)}; ví dụ {no_start1[:4]}")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
