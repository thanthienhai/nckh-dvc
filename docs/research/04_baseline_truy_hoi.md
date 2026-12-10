# 04. Baseline truy hồi thủ tục (BM25) và khoảng trống cần fine-tune

Ngày chạy: 2026-12-04. Mọi số liệu dưới đây lấy từ lần chạy thật của `scripts/baseline_bm25.py`; số thô ở `data/processed/baseline_bm25_results.json`.

## 1. Thiết lập

- Kho: `data/raw/procedures.jsonl`, 3.927 thủ tục (`formality_id` và `code` đều duy nhất).
- Eval: `data/raw/eval_preview_100.jsonl`, 100 câu. Nhãn = `procedure_id` (trùng `formality_id`). Có 81 câu khớp kho (đã kiểm: `primary_ma_thu_tuc` và `procedure_id` cùng trỏ một bản ghi ở cả 81 câu), 19 câu trỏ tới thủ tục không có trong kho. Chỉ tính chỉ số trên 81 câu khớp. Truy vấn chỉ là trường `question`; trường `ten` của eval không được dùng làm truy vấn hay tài liệu.
- BM25 tự cài (numpy), k1 = 1,2, b = 0,75 (mặc định, không tinh chỉnh trên 81 câu để tránh overfit). Hòa điểm xử lý theo thứ tự chỉ số ổn định.
- Token hóa: NFC, chữ thường, bỏ dấu câu, tách theo khoảng trắng (mỗi token là một âm tiết; không dùng bộ tách từ). `uni` = âm tiết đơn; `uni+bi` = âm tiết đơn + bigram âm tiết liền kề.
- Biểu diễn tài liệu: (a) `procedure_name`; (b) tên + `category_name`; (c) tên + 1.200 ký tự đầu của `execution_steps` + 600 ký tự đầu của `profile_components` ("rút gọn" là cắt theo ký tự).
- Chỉ số: Recall@k (k = 1, 5, 10, 20) và MRR (không cắt, tính trên toàn kho). Khoảng tin cậy 95% bằng bootstrap phần trăm, 10.000 lần lấy lại mẫu, seed 0.

## 2. Kết quả BM25 (n = 81 câu khớp)

| Biểu diễn | Token | R@1 | R@5 | R@10 | R@20 | MRR | R@10, CI 95% |
|---|---|---|---|---|---|---|---|
| (a) tên | uni | 70,4 | 88,9 | 91,4 | 92,6 | 0,782 | [85,2; 96,3] |
| (a) tên | uni+bi | 71,6 | 87,7 | 88,9 | 93,8 | 0,785 | [81,5; 95,1] |
| (b) tên + lĩnh vực | uni | 70,4 | 87,7 | 91,4 | 93,8 | 0,787 | [85,2; 96,3] |
| (b) tên + lĩnh vực | uni+bi | 71,6 | 87,7 | 91,4 | 93,8 | 0,786 | [85,2; 97,5] |
| (c) tên + bước + hồ sơ | uni | 45,7 | 75,3 | 84,0 | 90,1 | 0,575 | [75,3; 91,4] |
| (c) tên + bước + hồ sơ | uni+bi | 51,9 | 86,4 | 92,6 | 93,8 | 0,655 | [86,4; 97,5] |

CI 95% của R@1: (a) uni [60,5; 80,2]; (c) uni+bi [40,7; 63,0]. CI 95% của R@20: khoảng [86,4; 98,8] cho các cấu hình tên/tên+lĩnh vực.

Hiệu cặp (bootstrap cặp trên cùng 81 câu, R@10): (c) uni+bi trừ (a) uni+bi = +3,7 điểm, CI [-2,5; +9,9], không khác biệt có ý nghĩa. Thêm bigram cho (c): +8,6 điểm, CI [+3,7; +14,8], có ý nghĩa; thêm bigram cho (a): -2,5 điểm, CI [-6,2; 0,0], không rõ. Chênh lệch giữa (a), (b) và (c) uni+bi về R@10 nằm trong nhiễu mẫu.

### Theo q_type: R@10 (%) / MRR

| Cấu hình | scenario (n=25) | factual_lookup (n=27) | paraphrase (n=24) | aspect_* (n=4) | keyword_short (n=1) |
|---|---|---|---|---|---|
| (a) uni | 92 / 0,72 | 85 / 0,72 | 96 / 0,91 | 100 / 1,00 | 100 / 0,33 |
| (a) uni+bi | 88 / 0,76 | 81 / 0,73 | 96 / 0,86 | 100 / 1,00 | 100 / 0,12 |
| (b) uni | 88 / 0,75 | 85 / 0,72 | 100 / 0,89 | 100 / 1,00 | 100 / 0,17 |
| (b) uni+bi | 92 / 0,76 | 81 / 0,74 | 100 / 0,86 | 100 / 1,00 | 100 / 0,11 |
| (c) uni | 68 / 0,51 | 96 / 0,68 | 83 / 0,49 | 100 / 0,83 | 100 / 0,33 |
| (c) uni+bi | 84 / 0,55 | 96 / 0,77 | 96 / 0,60 | 100 / 1,00 | 100 / 0,20 |

R@1 (%) cùng thứ tự cột: (a) uni 60 / 63 / 88 / 100 / 0; (a) uni+bi 68 / 67 / 79 / 100 / 0; (c) uni+bi 40 / 67 / 42 / 100 / 0. `aspect_*` gộp `aspect_hoso` (3) và `aspect_phi_dk` (1); `keyword_short` chỉ có 1 câu khớp. Hai nhóm này quá nhỏ để rút kết luận.

Quan sát đáng tin nhất (đủ cỡ mẫu): biểu diễn (c) giúp `factual_lookup` (R@10 96% so với 81-85%) vì câu hỏi chi tiết ("thời hạn... là bao lâu") dùng từ nằm ở nội dung, nhưng làm tụt `scenario` và `paraphrase` ở R@1 và MRR (nội dung dài thêm nhiễu). Chênh lệch theo nhóm với n khoảng 25 vẫn trong nhiễu mẫu (mỗi câu đổi ~4 điểm).

### Thăm dò: hợp nhất RRF (không phải baseline chính)

RRF (k = 60) của (a) uni+bi và (c) uni+bi: R@1 60,5; R@5 87,7; R@10 96,3 (CI [91,4; 100,0]); R@20 97,5; MRR 0,729. Số "hoặc (a) hoặc (c) có gold trong top 10" = 95,1%. Cặp biểu diễn này chọn sau khi đã thấy kết quả nên số này lạc quan; RRF cũng kéo R@1 xuống so với (a). Chỉ dùng như gợi ý rằng hai biểu diễn bổ sung nhau về R@10.

### Tính theo 100 câu eval

Vì 19 câu không có đáp án trong kho, trần Recall trên 100 câu là 81%. R@10 trên 100 câu của các cấu hình tốt nhất chỉ khoảng 74-75/100 (ví dụ (b) uni: 74/81 khớp, tức 74/100; (c) uni+bi: 75/100).

## 3. Dense baseline: không chạy được

Máy có `sentence-transformers` 5.6.1, `torch` 2.6.0+cu124 và GPU CUDA, nhưng không có sẵn mô hình embedding nào trong cache HF (chỉ có các mô hình sinh văn bản). Đã thử đúng một lần `intfloat/multilingual-e5-small` (safetensors, không `trust_remote_code`, không token, không tài khoản): mọi yêu cầu `HEAD https://huggingface.co/intfloat/multilingual-e5-small/resolve/main/config.json` trả HTTP 429 (kể cả sau các lần thử nội bộ của thư viện `huggingface_hub`, tổng 97 giây), kết thúc bằng `OSError: couldn't connect to 'https://huggingface.co'`. Không thử lại, không đổi mô hình. Trạng thái ghi tại `data/processed/baseline_dense_results.json`. Việc cần làm sau: tải tay mô hình từ nguồn có thể truy cập, hoặc chờ hết giới hạn, rồi chạy lại `scripts/dense_baseline.py` (script sẵn sàng; chỉ chạy biểu diễn (a) và (c)).

## 4. Phân tích lỗi

Cấu hình BM25 tốt nhất theo MRR là (b) uni và chỉ trượt R@10 ở 7/81 câu (4 `factual_lookup`, 3 `scenario`). Số câu trượt R@10 theo cấu hình: (a) uni 7, (a) uni+bi 9, (b) uni 7, (b) uni+bi 7, (c) uni 13, (c) uni+bi 6. Để có đủ mẫu (yêu cầu 15), lấy hợp các câu trượt R@10 ở bất kỳ cấu hình nào: 18 câu, phân loại tay dưới đây (một người gán nhãn, nhãn là phán đoán, chưa có người thứ hai kiểm). Cột hạng ghi hạng gold ở (a) uni / (a) uni+bi / (c) uni / (c) uni+bi; số trong ngoặc là số cấu hình (trên 6) trượt R@10.

| Câu | q_type | Hạng gold | Nguyên nhân (phân loại tay) |
|---|---|---|---|
| factual_lookup-025 "Thời hạn giải quyết hồ sơ hợp lệ là bao lâu?" (6) | factual | 1816 / 1816 / 1072 / 928 | Câu mơ hồ, không có từ định danh thủ tục; không bộ truy hồi nào xử lý được nếu thiếu ngữ cảnh hội thoại |
| scenario-013 "người con ngoài giá thú... chính thức nhận con" (6) | scenario | 113 / 107 / 31 / 87 | Đồng nghĩa, diễn đạt đời thường so với thuật ngữ ("Đăng ký nhận cha, mẹ, con") |
| scenario-018 "tổ hợp tác thống nhất không tiếp tục hoạt động" (5) | scenario | 92 / 12 / 12 / 12 | Đồng nghĩa ("không tiếp tục hoạt động" so với "Chấm dứt hoạt động") và câu tình huống dài; đối thủ là các thủ tục cùng họ (tạm ngừng, thay đổi đăng ký tổ hợp tác) |
| paraphrase-023 "chia nhỏ hoặc gộp sổ đỏ đất" (4) | paraphrase | 13 / 13 / 76 / 82 | Đồng nghĩa ("sổ đỏ", "chia nhỏ/gộp" so với "Tách thửa hoặc hợp thửa đất") |
| factual_lookup-014 "đơn vị tổ chức xét thưởng" (2) | factual | 3 / 15 / 4 / 7 | Đồng nghĩa ("xét thưởng" so với "xét tặng giải thưởng"); hụt sát (hạng 3-21) |
| scenario-022 "thay đổi thông tin trong giấy chứng nhận đăng ký hoạt động thử nghiệm" (3) | scenario | 10 / 3 / 92 / 22 | Đồng nghĩa ("thay đổi" so với "sửa đổi, bổ sung") và họ thủ tục đồng tên khác hành động (cấp / cấp lại / cấp bổ sung sửa đổi); (c) bị nhiễu bởi chi tiết "công ty có vốn nước ngoài" |
| paraphrase-027 "gia hạn giấy phép dịch vụ game online tại địa phương" (1) | paraphrase | 1 / 4 / 15 / 8 | Đồng nghĩa ("game online" so với "trò chơi điện tử G2, G3, G4") và họ thủ tục G1/G2-G4 gần trùng |
| factual_lookup-000 "Thời hạn cấp giấy phép triển lãm..." (4) | factual | 55 / 26 / 4 / 3 | Họ thủ tục gần trùng tên (triển lãm mỹ thuật, nhiếp ảnh, của tổ chức quốc tế); câu hỏi không có từ phân biệt, (a) bị các tên ngắn hơn lấn |
| factual_lookup-004 "Sở Nội vụ... thu hồi giấy phép" (4) | factual | 131 / 73 / 1 / 1 | Thông tin phân biệt (Sở Nội vụ, thời hạn) nằm trong nội dung, không nằm trong tên; (c) giải quyết được |
| factual_lookup-012 "thông báo kết quả cấp CFS" (4) | factual | 292 / 409 / 4 / 1 | Cùng nhóm: từ chung ("tiếp nhận hồ sơ", "thông báo", "bao lâu") lấn từ đặc trưng "CFS" ở biểu diễn chỉ có tên (giả thuyết, chưa kiểm riêng; có 11 thủ tục mang "(CFS)" trong tên); (c) giải quyết được |
| scenario-000 "văn phòng đại diện của tổ chức nghiên cứu nước ngoài" (2) | scenario | 2 / 14 / 1 / 2 | Họ thủ tục gần trùng (lập mới, sửa đổi/gia hạn, của các loại tổ chức khác); bigram đẩy các tên "văn phòng đại diện của tổ chức..." khác lên |
| scenario-007 "gia hạn chỉ định cơ sở kiểm nghiệm thực phẩm" (1) | scenario | 3 / 3 / 17 / 3 | Tên trùng/gần trùng: kho có 3 thủ tục tên gần y hệt ("Đăng ký gia hạn... nhà nước", có thêm dấu chấm cuối, hoặc bỏ chữ "Đăng ký"); không thể phân biệt bằng tên |
| paraphrase-001 "thiết kế và xây dựng nút giao thông nối với đường địa phương" (1) | paraphrase | 1 / 1 / 15 / 3 | Tên trùng/gần trùng: kho có ít nhất 10 thủ tục "Chấp thuận thiết kế nút giao đấu nối với/vào/đối với đường địa phương đang khai thác" (một số khác nhau chỉ ở "với/vào", tiền tố "Thủ tục", hoặc địa danh) |
| scenario-012 "báo cáo đánh giá tác động môi trường" (1) | scenario | 1 / 1 / 68 / 8 | Khác cấp: hạng 2 của (a) là bản "(cấp Bộ)" của đúng thủ tục; (c) bị lẫn sang "Cấp giấy phép môi trường (cấp Bộ/Tỉnh)" |
| scenario-025 "vườn cây ăn trái... hỗ trợ" (2) | scenario | 1 / 1 / 29 / 28 | Biểu diễn (c) nhiễu: nội dung dài khớp từ chung làm mất tên đúng |
| scenario-005 "khai thác sân bay mới" (1) | scenario | 3 / 1 / 16 / 3 | Biểu diễn (c) nhiễu (như trên) |
| scenario-026 "mất giấy chứng nhận người có công" (1) | scenario | 3 / 2 / 376 / 4 | Biểu diễn (c) nhiễu (như trên) |
| paraphrase-024 "nhóm thương lượng về lương" (1) | paraphrase | 3 / 2 / 28 / 1 | Biểu diễn (c) nhiễu (như trên) |

Đếm theo nhóm nguyên nhân chính (18 câu): đồng nghĩa/diễn đạt: 6 (scenario-013, scenario-018, paraphrase-023, factual_lookup-014, scenario-022, paraphrase-027); thông tin phân biệt nằm ở nội dung, từ chung lấn từ đặc trưng: 3 (factual_lookup-004, -012, -000, trong đó -000 còn thuộc họ gần trùng); họ thủ tục gần trùng tên / khác cấp: 4 (scenario-000, scenario-007, paraphrase-001, scenario-012); nhiễu của biểu diễn (c) với câu tình huống dài: 4 (scenario-025, -005, -026, paraphrase-024); câu mơ hồ không định danh được: 1 (factual_lookup-025). Ghi chú về các nhóm bạn đặt ra: "từ khóa ngắn mơ hồ" không quan sát được vì chỉ có 1 câu `keyword_short` khớp kho (gold ở hạng cao nhưng không đứng đầu: R@10 = 100%, R@1 = 0, MRR 0,11-0,33).

Ở cấu hình tốt nhất (b) uni, 24/81 câu không đứng hạng 1; chỉ 4 trong số đó có top-1 là thủ tục "anh em" của gold (cùng tên sau khi bỏ ngoặc, hoặc gần trùng). Tức là trộn lẫn giữa các thủ tục gần trùng giải thích được một phần nhỏ lỗi hạng 1 ở bộ eval này, phần lớn là lỗi diễn đạt/từ khóa.

### Thủ tục tên trùng hoặc gần trùng trong kho (3.927 thủ tục)

| Cách đếm | Số nhóm | Số thủ tục nằm trong nhóm | Tỷ lệ kho | Nhóm lớn nhất |
|---|---|---|---|---|
| Trùng đúng từng ký tự `procedure_name` | 9 | 23 | 0,6% | 5 |
| Trùng sau chuẩn hóa (chữ thường, gộp khoảng trắng, bỏ dấu câu đầu/cuối) | 30 | 65 | 1,7% | 5 |
| Trùng sau khi bỏ mọi phần trong ngoặc, ví dụ "(cấp Tỉnh)" / "(cấp TW)" | 172 | 367 | 9,3% | 6 |
| Gần trùng: Jaccard >= 0,9 trên tập âm tiết của tên (đã bỏ ngoặc), gộp theo thành phần liên thông | 399 | 874 | 22,3% | 6 |

Cách đếm cuối là cận dưới: chuỗi "Chấp thuận thiết kế nút giao đấu nối với/vào đường địa phương đang khai thác" chỉ khác nhau một âm tiết nên có Jaccard khoảng 0,86, dưới ngưỡng 0,9, và không bị gộp. Trong 81 thủ tục là gold, 8 thủ tục có "anh em" tên-trùng-sau-bỏ-ngoặc và 17 có "anh em" gần trùng Jaccard >= 0,9 (khớp đúng chuỗi: 0). Ví dụ nhóm khác chỉ ở cấp: "Trình báo mất hộ chiếu phổ thông (thực hiện tại cấp xã / cấp tỉnh / cấp trung ương)", "Cấp thị thực cho người nước ngoài tại Việt Nam (thực hiện tại cấp Trung ương / cấp tỉnh)". Việc phân biệt các thủ tục này phải dựa vào cơ quan thực hiện, cấp, địa danh (các trường khác tên), không phải từ tên.

## 5. Giới hạn

- n = 81 nhỏ: CI 95% của R@10 rộng khoảng 11-12 điểm (ví dụ (b) uni: [85,2; 96,3]); đa số khác biệt giữa các cấu hình nằm trong CI. `aspect_*` (n = 4) và `keyword_short` (n = 1) không đủ để kết luận.
- Chọn "cấu hình tốt nhất" theo MRR trên cùng 81 câu dùng để báo cáo, nên số của cấu hình đó hơi lạc quan; k1, b không tinh chỉnh.
- Phần nhãn nguyên nhân là phân loại tay của một người, chưa có đồng gán nhãn.
- Câu eval do mô hình ngôn ngữ sinh từ chính thủ tục (nhiều câu `paraphrase` và `scenario` dùng lại cụm từ trong tên), nên BM25 có lợi thế khớp từ vựng; chưa đại diện cho cách người dân hỏi thật. Cần bộ hỏi do người viết để đo khoảng trống thật.
- 19/100 câu trỏ thủ tục ngoài kho (không tên nào trong số đó xuất hiện sau chuẩn hóa tên; nhiều câu có thủ tục "cùng họ" trong kho); các câu này không nằm trong số liệu trên và hệ thống thật cần xử lý (từ chối hoặc báo không tìm thấy).
- Token hóa theo âm tiết, chưa có bộ tách từ tiếng Việt, chưa loại từ dừng ở phía truy vấn; hai điều này là hướng cải thiện rẻ nhất trước khi quyết định fine-tune.
- Dense baseline chưa có số liệu (mục 3), nên chưa so sánh được BM25 với embedding.

## 6. Hàm ý cho fine-tune

- R@10 của BM25 đã khoảng 89-93% trên 81 câu khớp; khoảng trống lớn hơn nằm ở R@1/MRR (R@1 khoảng 70% với tên, MRR khoảng 0,78) và ở việc chọn đúng giữa các thủ tục gần trùng. Mục tiêu hợp lý: mô hình xếp hạng lại hoặc chọn thủ tục trong top 10-20 của BM25, cộng khả năng hỏi lại khi câu mơ hồ hoặc khi có nhiều thủ tục khác cấp.
- Hai biểu diễn bổ sung nhau (RRF lên R@10 96,3% so với 88,9-92,6%); nên tính dense/hybrid trước khi coi BM25 tên là trần.
- Đánh giá cần tách riêng: câu ngoài kho (19%), nhóm thủ tục gần trùng, và câu mơ hồ không định danh được.

## 7. Tái lặp

```bash
cd /c/Users/PC/Coding/thienthan/THS/nckh-dvc
python -I -X utf8 scripts/baseline_bm25.py      # ~20 giây, không cần mạng, ghi data/processed/baseline_bm25_results.json
python -I -X utf8 scripts/dense_baseline.py     # cần mạng tới huggingface.co; lần chạy này thất bại do HTTP 429
```

Phụ thuộc: Python 3.13, numpy 2.2.6 (BM25 tự cài, không cần `rank_bm25`). Các lệnh dùng `-I` vì dữ liệu tải về coi là không tin cậy.
