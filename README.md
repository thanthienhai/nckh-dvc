# nckh-dvc

Dữ liệu huấn luyện cho mô hình nhỏ chọn thủ tục hành chính và bước đang cần, phục vụ chatbot dịch vụ công tiếng Việt.

Mô hình nhận câu hỏi của người dân cùng một danh sách thủ tục ứng viên, rồi trả về một JSON: chọn thủ tục nào, bước nào, hoặc từ chối khi không ứng viên nào đúng. Repo này chứa script dựng bộ dữ liệu đó, prompt để nhờ LLM viết câu hỏi, và tài liệu thiết kế.

## Trạng thái (10/12/2026)

- Script chọn thủ tục đích, lắp mẫu và chặn mẫu vượt giới hạn token đã chạy được trọn luồng.
- Đã chọn 200 thủ tục đích và tạo prompt trong `data/processed/bo_200/`. Chưa có câu hỏi, nên chưa có file huấn luyện cho bộ này.
- Nhiễu đang lấy bằng BM25 dùng tạm, chưa có retriever thật và chưa có đồ thị nhầm lẫn giữa các thủ tục.
- Prompt mới chạy thử với model Claude đóng vai chat app. Chưa thử trên NotebookLM, ChatGPT hay Gemini.
- Chưa có mã huấn luyện trong repo.

Chi tiết từng phần đã làm và chưa làm nằm ở mục 2.1 của [tài liệu pipeline](docs/2026-12-08-pipeline-du-lieu-function-calling.md).

## Một mẫu huấn luyện

Mỗi dòng trong `train.jsonl` / `dev.jsonl` là một hội thoại ba tin nhắn kèm khoá `meta`.

Tin nhắn `user`:

```
CÂU HỎI:
<câu hỏi của người dân>

ỨNG VIÊN:
[1.012749] Hỗ trợ chi phí khuyến khích sử dụng hình thức hỏa táng
B1: <nguyên văn bước 1>
B2: <nguyên văn bước 2>
B3: <nguyên văn bước 3>

[1.014581] <tên thủ tục ứng viên khác>
B1: ...
```

Tin nhắn `assistant`:

```json
{"hanh_dong": "tra_loi", "ma": "1.012749", "buoc": 1}
{"hanh_dong": "tu_choi", "ma": null, "buoc": null}
```

- Mỗi ứng viên hiện đủ mọi bước, nguyên văn, không cắt. Mẫu quá dài thì bớt ứng viên.
- Số ứng viên là 4, 6 hoặc 8 tuỳ độ khó; thứ tự đã xáo.
- Mẫu từ chối có ba kiểu: bỏ thủ tục đích khỏi ứng viên, retriever bỏ sót thủ tục đích, câu hỏi ngoài phạm vi.

Bộ mẫu để đọc thử: `data/processed/mau_v2/xem_mau.md` (18 mẫu).

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `scripts/` | Script tải dữ liệu, tách bước, chia tập, dựng bộ dữ liệu, vẽ hình |
| `prompts/webchat/` | Ba prompt mẫu cho chat app và NotebookLM, kèm [hướng dẫn dùng](prompts/webchat/README.md) |
| `docs/` | Tài liệu thiết kế, ghi chú nghiên cứu (`research/`), mẫu minh hoạ (`mau_dataset/`), hình (`hinh/`) |
| `data/` | Dữ liệu thô và dữ liệu đã xử lý. Không đưa lên git; tạo lại bằng script |

## Cài đặt

Cần Python 3.10 trở lên.

- `numpy`: BM25 và các script dựng dữ liệu.
- `transformers`: đếm token bằng tokenizer `Qwen/Qwen3-0.6B` (tải từ Hugging Face ở lần chạy đầu). Không có thì thêm `--uoc-luong-token` để ước lượng theo số ký tự.
- `matplotlib`: chỉ cần cho các script vẽ hình `ve_*.py`.

Mọi lệnh chạy từ thư mục gốc của repo, theo dạng `python -I -X utf8 scripts/<tên>.py`.

## Chuẩn bị dữ liệu nguồn

```
python -I -X utf8 scripts/fetch_procedures.py      # tải 3.927 thủ tục -> data/raw/procedures.jsonl
python -I -X utf8 scripts/parse_steps.py           # tách bước -> data/processed/procedures_steps.jsonl
python -I -X utf8 scripts/split_by_procedure.py    # chia train/dev theo thủ tục -> data/processed/split.json
```

Kho thủ tục lấy từ bộ `tmquan/dichvucong-gov-vn` trên Hugging Face. Việc chia tập làm theo thủ tục, và loại mọi thủ tục có trong bộ đánh giá.

## Dựng bộ dữ liệu

Prompt trong `prompts/webchat/` là khuôn mẫu, không dán trực tiếp. Script điền dữ liệu vào khuôn rồi ghi ra các file prompt hoàn chỉnh; bạn dán các file đó vào chat app, lưu câu trả lời, rồi chạy script đọc bằng regex.

Các lệnh dưới dùng thư mục `data/processed/bo_200`; đổi `--pilot` để làm bộ khác.

### Bước 1. Chọn thủ tục đích

```
python -I -X utf8 scripts/xay_dataset.py chon --n 200 --pilot data/processed/bo_200
```

Lệnh chọn thủ tục đích, bước cần hỏi và kiểu câu hỏi, ghi vào `plan.json` và `gold_batch_*.json`. Chạy lại lệnh này sẽ ghi đè kế hoạch cũ, nên mỗi bộ dữ liệu dùng một thư mục riêng.

### Bước 2. Tạo file prompt

```
python -I -X utf8 scripts/prompt_webchat.py tao --kieu cau_hoi --pilot data/processed/bo_200
python -I -X utf8 scripts/prompt_webchat.py tao --kieu ngoai_pham_vi --n 40 --pilot data/processed/bo_200
```

- `webchat/cau_hoi/prompt_lo_000.txt`, `prompt_lo_001.txt`...: mỗi file 10 thủ tục, LLM viết một câu hỏi cho mỗi thủ tục.
- `webchat/ngoai_pham_vi/prompt_n000.txt`, `prompt_n020.txt`...: mỗi file xin 20 câu ngoài phạm vi. Muốn xin thêm mà không trùng mã thì dùng `--bat-dau 40`.

### Bước 3. Dán vào chat app

**ChatGPT, Gemini, Claude:**

1. Mở một cuộc trò chuyện mới cho mỗi file prompt.
2. Dán toàn bộ nội dung file. Nếu dài quá thì đính kèm file và gõ: `Làm đúng yêu cầu trong file đính kèm.`
3. Bấm nút chép của khối mã trong câu trả lời.

**NotebookLM** (ô chat chỉ nhận tin nhắn ngắn, nên prompt đi vào bằng đường nguồn):

1. Tạo notebook mới, tải file prompt lên làm nguồn. Mỗi lượt chỉ bật một file.
2. Gõ: `Làm đúng nhiệm vụ ghi trong nguồn. Chỉ trả về một khối mã theo đúng định dạng nguồn yêu cầu, không chèn chú thích nguồn.`
3. Chép câu trả lời.

NotebookLM hợp với prompt sinh câu hỏi và giải mù. Prompt ngoài phạm vi nên dùng chat app thường. Cách dùng với NotebookLM chưa được kiểm bằng một lượt chạy thật.

Nên dán thử một file trước rồi chạy bước 5, để xem chat app có trả đúng định dạng không, rồi mới làm các file còn lại.

### Bước 4. Lưu câu trả lời

Dán mỗi câu trả lời vào một file `.txt` trong thư mục `tra_loi/` nằm cạnh prompt, tên tuỳ ý:

```
data/processed/bo_200/webchat/cau_hoi/tra_loi/lo_000.txt
data/processed/bo_200/webchat/ngoai_pham_vi/tra_loi/n000.txt
```

Câu trả lời đúng có dạng mỗi mục một dòng, các trường ngăn bằng `@@`:

```
@@ s000 @@ <câu hỏi> @@
@@ n000 @@ <loại> @@ <câu hỏi> @@
```

Không cần dọn tay: bộ đọc tự bỏ lời dẫn, số thứ tự, chữ in đậm và chú thích nguồn `[1]`.

### Bước 5. Đọc câu trả lời bằng regex

```
python -I -X utf8 scripts/prompt_webchat.py doc --kieu cau_hoi --pilot data/processed/bo_200
python -I -X utf8 scripts/prompt_webchat.py doc --kieu ngoai_pham_vi --pilot data/processed/bo_200
```

Lệnh in ra số câu đạt, số câu bị luật kiểm tra loại (kèm lý do) và số mục chưa có câu. Kết quả ghi vào `questions_batch_webchat.json` và `ngoai_pham_vi_webchat.json`.

Nếu còn mục thiếu hoặc bị loại, lệnh ghi thêm `webchat/cau_hoi/prompt_lam_lai.txt`. Dán file đó vào chat app, lưu câu trả lời vào `tra_loi/`, rồi chạy lại lệnh `doc`. Câu trong file mới hơn sẽ thay câu cũ của cùng mã.

### Bước 6. Lắp thành dataset

```
python -I -X utf8 scripts/xay_dataset.py lap --pilot data/processed/bo_200
```

Lệnh dựng ứng viên theo từng câu hỏi, gán nhãn, chặn mẫu vượt giới hạn token, rồi ghi `train.jsonl` và `dev.jsonl`. Nếu vẫn còn mục chưa có câu hỏi mà muốn lắp ngay, thêm `--cho-phep-thieu`.

### Bước 7. Giải mù để bắt nhãn sai

```
python -I -X utf8 scripts/prompt_webchat.py tao --kieu giai_mu --pilot data/processed/bo_200
```

1. Dán các file `webchat/giai_mu/prompt_lo_*.txt` vào một chat app khác với app đã viết câu hỏi.
2. Lưu câu trả lời vào `webchat/giai_mu/tra_loi/`, đặt tên theo app, ví dụ `gemini_lo_000.txt`. Phần tên trước `_lo_` được coi là tên người giải.
3. Chạy:

```
python -I -X utf8 scripts/prompt_webchat.py doc --kieu giai_mu --pilot data/processed/bo_200
```

Lệnh liệt kê các mẫu mà người giải chọn khác nhãn, hoặc cho rằng còn ứng viên khác cũng khớp, và ghi vào `giai_mu.json`. Nó không tự sửa `train.jsonl` hay `dev.jsonl`; mẫu bị nêu cần người xem lại.

### File kết quả

Kết quả nằm trong thư mục `--pilot`:

| File | Nội dung |
|---|---|
| `plan.json`, `gold_batch_*.json` | Thủ tục đích, bước cần hỏi, kiểu câu hỏi |
| `questions_batch_webchat.json`, `ngoai_pham_vi_webchat.json` | Câu hỏi đã đọc từ chat app |
| `train.jsonl`, `dev.jsonl` | Mẫu huấn luyện |
| `l1_loai.json` | Câu hỏi bị loại và lý do |
| `giai_mu.json` | Mẫu mà người giải không khớp với nhãn, cần người xem lại |

Các tuỳ chọn hay dùng của `xay_dataset.py lap`:

| Tuỳ chọn | Tác dụng |
|---|---|
| `--max-tokens 8192` | Giới hạn token của cả mẫu. Phải khớp `max_length` lúc huấn luyện |
| `--k 5` | Cố định số ứng viên thay vì 4/6/8 theo độ khó |
| `--cho-phep-thieu` | Bỏ qua mục chưa có câu hỏi thay vì dừng |
| `--tokenizer <tên>` | Đổi tokenizer dùng để đếm token |

## Các script khác

| Script | Việc |
|---|---|
| `baseline_bm25.py` | Baseline truy hồi thủ tục bằng BM25 tự cài; `xay_dataset.py` dùng lại lớp BM25 này |
| `dense_baseline.py` | Baseline truy hồi bằng `intfloat/multilingual-e5-small` |
| `tao_mau_dataset.py`, `tao_mau_02.py`, `tao_mau_03.py`, `tao_mau_04.py` | Dựng bốn mẫu minh hoạ các định dạng đã cân nhắc, ghi vào `docs/mau_dataset/`. Không thuộc luồng dựng dữ liệu |
| `ve_*.py`, `hinh_lib.py` | Vẽ hình cho báo cáo, ghi vào `docs/hinh/` |

## Tài liệu

- [Pipeline dữ liệu function calling](docs/2026-12-08-pipeline-du-lieu-function-calling.md): thiết kế đầy đủ, các bước S0–S6, phạm vi lõi và mở rộng, việc còn lại.
- [Thiết kế dữ liệu SFT](docs/sft_design.md): bản nháp trước đó.
- [`docs/research/`](docs/research/): ghi chú tổng hợp về chọn thủ tục, chọn bước, công thức huấn luyện, baseline truy hồi.
- [Hướng dẫn prompt cho chat app](prompts/webchat/README.md).

## Giới hạn cần biết

- **Nhãn có thể sai** khi một thủ tục nhiễu cũng khớp với câu hỏi. Bước giải mù bắt được một phần; mẫu từ chối vẫn cần người duyệt.
- **Tokenizer dùng tạm.** Số token đếm bằng `Qwen/Qwen3-0.6B` có thể lệch vài token so với model đích, nên mẫu sát giới hạn có thể vượt.
- **113 thủ tục nhiều nhánh** không được chọn làm đích, vì số bước lặp lại giữa các nhánh.
- **Tập dev nhỏ:** chỉ 174 thủ tục dev đủ điều kiện làm đích.
