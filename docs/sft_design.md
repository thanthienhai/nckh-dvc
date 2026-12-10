# Thiết kế dữ liệu SFT: trợ lý thủ tục dịch vụ công

Trạng thái: bản nháp 2026-12-04, dựa trên `tmquan/dichvucong-gov-vn` (đã tải đủ 3.927 thủ tục) và 100 dòng xem trước của `MinhTriet/dvc-arc-eval`.

## Nguyên tắc
1. Model **đọc bản ghi thủ tục được cấp trong ngữ cảnh (RAG) rồi trả lời**, không học thuộc nội dung. Thủ tục, phí và văn bản pháp luật đổi liên tục; học thuộc sẽ sai theo thời gian.
2. Nhãn "bước" lấy từ bộ tách (`scripts/parse_steps.py`), không để LLM tự bịa. LLM chỉ viết câu hỏi và văn phong trả lời.
3. Chia train/dev/test theo **thủ tục** (`scripts/split_by_procedure.py`), loại mọi thủ tục có trong bộ eval.

## Định dạng mẫu (JSONL, kiểu chat)
```json
{"id": "...", "type": "current_step", "procedure_id": "<formality_id>", "branch": 0,
 "messages": [
  {"role": "system", "content": "Bạn là trợ lý dịch vụ công. Chỉ trả lời dựa trên <thu_tuc>. Thiếu thông tin thì nói rõ."},
  {"role": "user", "content": "<thu_tuc>{bản ghi rút gọn: tên, mã, bước, hồ sơ, phí, thời hạn, cơ quan}</thu_tuc>\nTôi đã nộp hồ sơ online, giờ đang chờ xác nhận, vậy là bước nào?"},
  {"role": "assistant", "content": "Bạn đang ở Bước 2 ... Bước tiếp theo là ..."}],
 "gold": {"step": 2, "next_step": 3}}
```

## Các loại mẫu
| type | Nội dung | Nhãn kiểm chứng |
|---|---|---|
| `what_is` | Thủ tục là gì, ai làm, kết quả | từ `procedure_name`, `results`, `target_objects` |
| `field_qa` | Hồ sơ, phí, thời hạn, điều kiện, căn cứ pháp lý | trích nguyên văn từ trường tương ứng |
| `current_step` | Người dân kể tình trạng, model xác định bước hiện tại và bước kế | `gold.step` từ parser |
| `clarify` | Thủ tục có nhiều nhánh ("Trường hợp A/B"): hỏi lại trước khi chỉ dẫn | nhãn nhánh từ parser |
| `abstain` | Thông tin không có trong ngữ cảnh: nói không có, hướng dẫn tra cổng | ngữ cảnh bị cắt có chủ đích |

## Kiểm chứng tự động (loại mẫu không qua)
- Mọi số tiền, số ngày, mã thủ tục, tên cơ quan trong câu trả lời phải xuất hiện trong bản ghi.
- Với `current_step`: bước model nêu phải khớp `gold.step` khi chạy lại bằng model chấm độc lập.
- Bỏ thủ tục mà parser không tách được bước (xem hạn chế bên dưới) khỏi loại `current_step`.

## Hạn chế đã biết
- Parser chia: `numbered` 49%, `bullet` 42%, `paragraph` 8%, `single` 1%. Nhóm `bullet` và `paragraph` không có "Bước N" gốc, nên "bước" ở đó là dòng/gạch đầu dòng và có thể sai (tối đa 46 "bước"). Khuyến nghị: chỉ dùng `numbered` (1.916 thủ tục) cho `current_step` ở vòng đầu.
- 113 thủ tục nhiều nhánh; nhãn nhánh chỉ nhận được cho một phần (132 nhánh có nhãn), một số nhánh vẫn trống nhãn (ví dụ `1.014257`).
- 56 thủ tục `numbered` không bắt đầu từ Bước 1 (cần xem tay).
- **19/100 câu eval trỏ tới thủ tục không có trong kho** (không khớp cả mã lẫn tên). Eval nhiều khả năng sinh từ bản chụp lớn hơn. Hệ quả: recall truy hồi tối đa chỉ ~81% nếu dùng đúng kho này; cần báo cáo riêng, hoặc tìm bản kho đủ.
- Chưa xem được các loại mẫu đa lượt (`history`, `follow_up`, `expected`, `past`, `layer`) của dvc-arc-eval vì HF chặn tải (429) và viewer của repo hỏng. Cần token HF hoặc file tải tay.
