# Prompt cho chat app và NotebookLM

Ba prompt mẫu trong thư mục này được `scripts/prompt_webchat.py` điền dữ liệu, chia lô, rồi đọc lại câu trả lời bằng regex.

| File mẫu | `--kieu` | LLM làm gì | Kết quả sau khi đọc |
|---|---|---|---|
| `01_sinh_cau_hoi.txt` | `cau_hoi` | Viết một câu hỏi cho mỗi thủ tục đích, đúng bước cần hỏi | `questions_batch_webchat.json` |
| `02_ngoai_pham_vi.txt` | `ngoai_pham_vi` | Viết câu hỏi ngoài phạm vi (năm loại) để làm mẫu từ chối | `ngoai_pham_vi_webchat.json` |
| `03_giai_mu.txt` | `giai_mu` | Giải lại các mẫu đã lắp mà không thấy nhãn | `giai_mu.json` |

LLM chỉ viết câu hỏi và giải mù. Tập ứng viên, nhãn và file huấn luyện do `scripts/xay_dataset.py lap` dựng.

## Định dạng câu trả lời

Mỗi mục một dòng, các trường ngăn bằng `@@`, cả câu trả lời nằm trong một khối mã:

```
@@ s000 @@ <câu hỏi> @@
@@ n000 @@ <loại> @@ <câu hỏi> @@
@@ m001 @@ <mã thủ tục hoặc KHONG> @@ <số bước hoặc 0> @@ <mã khác cũng khớp hoặc KHONG> @@
```

Bộ đọc chịu được các lệch thường gặp: thiếu khối mã, có lời dẫn trước và sau, đánh số hoặc in đậm đầu dòng, chú thích nguồn `[1]` của NotebookLM, câu hỏi bị xuống dòng, thiếu dấu `@@` đóng. Dòng nào không đọc được thì lệnh `doc` báo tên file và mã mục.

## Các bước

Mọi lệnh nhận `--pilot <thư mục dữ liệu>`; mặc định là `data/processed/pilot`.

```
python -I -X utf8 scripts/xay_dataset.py chon --n 200            # chọn thủ tục đích
python -I -X utf8 scripts/prompt_webchat.py tao --kieu cau_hoi    # ghi webchat/cau_hoi/prompt_lo_*.txt
#   dán từng prompt vào chat app, lưu mỗi câu trả lời thành một file .txt trong webchat/cau_hoi/tra_loi/
python -I -X utf8 scripts/prompt_webchat.py doc --kieu cau_hoi    # đọc, kiểm luật L1, ghi prompt_lam_lai.txt nếu còn thiếu

python -I -X utf8 scripts/prompt_webchat.py tao --kieu ngoai_pham_vi --n 100
python -I -X utf8 scripts/prompt_webchat.py doc --kieu ngoai_pham_vi

python -I -X utf8 scripts/xay_dataset.py lap                      # dựng train.jsonl, dev.jsonl

python -I -X utf8 scripts/prompt_webchat.py tao --kieu giai_mu    # dùng chat app KHÁC với app đã viết câu hỏi
python -I -X utf8 scripts/prompt_webchat.py doc --kieu giai_mu    # ghi giai_mu.json, liệt kê mẫu cần người xem
```

- **Làm lại:** câu bị luật L1 loại hoặc mục chưa có câu được gom vào `prompt_lam_lai.txt`, kèm lý do bị loại. Dán file đó, lưu câu trả lời vào `tra_loi/`, chạy lại `doc`. File trả lời mới hơn ghi đè câu cũ của cùng mã.
- **Lắp khi còn thiếu:** `xay_dataset.py lap --cho-phep-thieu` bỏ qua mục chưa có câu hỏi.
- **Xin thêm câu ngoài phạm vi:** dùng `--bat-dau 100` để mã không trùng với lượt trước.
- **Giải mù với nhiều app:** đặt tên file theo app, ví dụ `gemini_lo_000.txt`, `chatgpt_lo_000.txt`. Phần tên trước `_lo_` là tên người giải; mỗi người giải là một phiếu.
- **Kích thước prompt giải mù:** mặc định 45.000 ký tự dữ liệu mỗi prompt (`--ky-tu-moi-lo`). Với NotebookLM có thể tăng lên vì nguồn tải lên nhận file dài.

## Dùng với chat app (ChatGPT, Gemini, Claude...)

1. Mở cuộc trò chuyện mới cho mỗi file prompt.
2. Dán toàn bộ nội dung file, hoặc đính kèm file và gõ: `Làm đúng yêu cầu trong file đính kèm.`
3. Bấm nút chép của khối mã trong câu trả lời, dán vào một file `.txt` trong `tra_loi/`.

## Dùng với NotebookLM

Ô chat của NotebookLM chỉ nhận tin nhắn ngắn, nên prompt đi vào bằng đường nguồn:

1. Tạo notebook mới, tải file prompt lên làm nguồn (file `.txt` được nhận trực tiếp). Mỗi notebook chỉ bật một file prompt mỗi lượt.
2. Gõ vào ô chat:
   `Làm đúng nhiệm vụ ghi trong nguồn. Chỉ trả về một khối mã theo đúng định dạng nguồn yêu cầu, không chèn chú thích nguồn.`
3. Chép câu trả lời vào một file `.txt` trong `tra_loi/`.

NotebookLM chỉ trả lời dựa trên nguồn, nên hợp với `cau_hoi` và `giai_mu`. Với `ngoai_pham_vi` nên dùng chat app thường, vì việc đó cần LLM tự nghĩ ra chủ đề ngoài nguồn.

## Đã thử đến đâu

- Ba prompt đã chạy thử một lượt với model Claude (Sonnet và Haiku) đóng vai chat app, trên bộ `data/processed/mau_v2/`: bộ đọc tách được 100% dòng trả về.
- Chưa thử trên NotebookLM, ChatGPT hay Gemini thật. Phần hướng dẫn NotebookLM ở trên viết theo cách sản phẩm hoạt động, chưa kiểm chứng bằng một lượt chạy.
