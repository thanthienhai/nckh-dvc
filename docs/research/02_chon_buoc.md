# Nghiên cứu mảng "chọn bước" (step selection) cho chatbot dịch vụ công

Trạng thái: bản nghiên cứu 2026-12-04. Phạm vi: chỉ phần chọn đúng bước để trả lời ("thủ tục là gì, tôi đang ở bước nào / bước tiếp theo là gì"). Việc chọn thủ tục (truy hồi) thuộc agent khác.

Quy ước về nguồn: mọi bài trong bảng dưới đây đều do công cụ alphaXiv trả về và đã được đọc nội dung PDF (hỏi trực tiếp vào bài) trước khi ghi số liệu. Số liệu nào không đọc được thì ghi "chưa xác minh". Không có bài nào được trích từ trí nhớ.

## 1. Tóm tắt dữ liệu của dự án (đo trực tiếp từ `data/processed/procedures_steps.jsonl`)

| Nhóm | Số nhánh | Số bước trung bình / nhánh | Số bước tối đa | Nhánh chỉ có 1 bước |
|---|---|---|---|---|
| numbered | 2.087 (từ 1.916 thủ tục) | 3,32 | 11 | 49 |
| bullet | 1.666 | 5,19 | 46 | 0 |
| paragraph | 317 | 3,75 | 24 | 0 |
| single | 28 | 1 | 1 | 28 |

Ngoài ra: 113 thủ tục nhiều nhánh; 56 thủ tục numbered không bắt đầu từ Bước 1.

Hệ quả cho bài toán: ở nhóm numbered trung bình chỉ khoảng 3 bước, nên một bộ chọn ngẫu nhiên đã đúng khoảng 30% và "lệch một bước" chiếm phần lớn lỗi. Vì vậy phải báo cáo đối chiếu với baseline ngẫu nhiên/đa số và tách riêng lỗi lệch một bước (mục 6). Quan sát từ một bản ghi: nhiều "bước" mô tả việc của cơ quan nhà nước chứ không phải của người dân (ví dụ "Trong vòng 5 ngày làm việc ... cơ quan cấp hoặc không cấp giấy"). Khi người dân nói "tôi đang chờ kết quả" thì bước đúng là bước của cơ quan, không phải bước họ vừa làm.

## 2. Bảng bài báo đã đọc

Cột "Mức đọc": PDF = đã hỏi nội dung PDF qua `answer_pdf_queries`.

| arXiv ID | Năm | Bài | Đóng góp chính | Số liệu đọc được | Dùng cho | Mức đọc |
|---|---|---|---|---|---|---|
| 1809.01494 | 2018 | Interpretation of Natural Language Rules in Conversational Machine Reading (ShARC) | Định nghĩa bài toán đọc luật rồi trả Yes/No/Irrelevant hoặc hỏi lại; 32.436 mẫu từ 948 đoạn luật, 264 nguồn gov | Người gán nhãn thống nhất 72,3% khi quyết định Yes/No/hỏi-tiếp, kappa 0,82; độ chính xác người 93,9% khi phân loại Yes/No/hỏi-tiếp; Random Forest 0,808 micro (không có scenario); mô hình gộp 61,9 micro; đã ghi nhận tách "rule text" bằng heuristic gom đoạn và gạch đầu dòng | (c), (d) | PDF |
| 2005.12484 | 2020 | Explicit Memory Tracker with Coarse-to-Fine Reasoning for CMR (EMT) | Theo dõi trạng thái thỏa mãn của từng câu luật (Entailment/Contradiction/Unknown) rồi quyết định, sau đó trích span để sinh câu hỏi | Test ShARC: 69,1 micro, 74,6 macro, BLEU4 49,5; trên dev bỏ nhánh entailment hạ micro 71,36 xuống 67,81, bỏ tracker còn 67,42; lớp Inquire 70,8 | (b), (c) | PDF |
| 2102.08633 | 2021 | Open-Retrieval Conversational Machine Reading (OR-ShARC, MUDERN) | Đặt ShARC trong bối cảnh phải truy hồi luật; mô hình đọc nhiều đoạn | Test: 75,2 micro; trên luật đã thấy 88,1 và luật chưa thấy 66,0 micro. Lưu ý công cụ báo tác giả rút v2; bản v3 (11/2021) vẫn còn, nên dùng thận trọng | (c); cảnh báo về tổng quát hóa sang thủ tục mới | PDF |
| 2104.00783 | 2021 | Action-Based Conversations Dataset (ABCD) | 10.042 hội thoại, 55 ý định, mỗi ý định ứng với đúng một chuỗi hành động theo "Agent Guidelines"; định nghĩa Action State Tracking và Cascading Dialogue Success | Người 82,7% cascading; mô hình tốt nhất 31,9%; chọn loại bước kế (làm hành động/nói/kết thúc) đạt 87–88% còn người 84,0%; cho biết đúng ý định + guideline thì lên 32,7%; guideline dùng để che hành động không hợp lệ nhưng khi phân loại ý định sai thì tụt xuống 30,6% | (b), (d) | PDF |
| 2307.16081 | 2023 | TacoBot (Roll Up Your Sleeves) | Bot Alexa Prize TaskBot: máy trạng thái phân cấp, mỗi bước là một trạng thái, ngăn xếp lịch sử để lùi bước; bộ phân loại loại câu hỏi dùng văn bản bước hiện tại làm ngữ cảnh | QA đọc hiểu: ghép bước hiện tại cùng 2 bước trước (n=2); 5.183 cặp QA (752 không trả lời được); 1,02 triệu công thức, 93,1 nghìn bài wikiHow. Bài không báo số đo độ chính xác theo dõi bước (chưa xác minh) | (a), (b) | PDF |
| 2503.06706 | 2025 | PFDial (Structured Dialogue Instruction Fine-tuning Based on UML Flowcharts) | Biến lưu đồ thành năm-bộ (mô tả lưu đồ, trạng thái hiện tại, lời người dùng, trạng thái kế, lời bot); SFT mô hình nhỏ; có tập bước lùi PFDial-H | 12.705 mẫu từ 440 lưu đồ; Qwen2.5-0,5B đạt 91,35% OOD, Llama-3.1-8B 97,29% so với GPT-4o 86,29%; nhánh quyết định GPT-4o chỉ 51,80%, 8B đạt 96,88%; 800 mẫu đã đưa 7B qua 90% OOD, lợi suất giảm sau khoảng 3.000 mẫu; bước lùi: GPT-4o 58,75%, 7B huấn luyện gộp 76,25% | (b), (d) | PDF |
| 2511.15976 | 2025 | TOD-ProcBench | Tài liệu hướng dẫn kiểu điều kiện-hành động nhiều tầng (từ ABCD); 3 tác vụ gồm chọn đoạn hướng dẫn và hành động kế, phát hiện vi phạm, sinh phản hồi tuân thủ | 769 cặp đạt chất lượng; hội thoại một phần: 6.953 mẫu từ 1.004 hội thoại; phát hiện vi phạm tốt nhất 0,7608 (Claude 3.7 Sonnet); tỷ lệ tuân thủ khi sinh: Claude 3.7 Sonnet 0,95 nhưng Qwen3-14B 0,23 và Llama3.3-70B 0,14 ở tiếng Anh, tác giả cho là do không theo định dạng yêu cầu; người chấm đồng ý 82% về độ chính xác tài liệu sinh bằng LLM, còn thiếu thông tin ở 15% | (d); cảnh báo nhãn do LLM sinh | PDF |
| 2402.10466 | 2024 | LLM as Zero-shot DST through Function Calling (FnCTOD) | Coi mỗi miền là một hàm, theo dõi trạng thái = sinh lời gọi hàm; tách 2 bước chọn hàm rồi sinh đối số | Llama2-13B tinh chỉnh bằng 7.200 hội thoại (200/miền) đạt xấp xỉ ChatGPT, JGA trung bình 59,54; 200/miền là tối ưu, nhiều hơn thì hơi tụt; độ chính xác chọn hàm 88,6–95,5% | (b), (d) | PDF |
| 2610.28686 | 2026 | A Small Model Asks Better (ClariEdge) | Phân loại "CLEAR hay hỏi lại" kèm sinh câu hỏi; LoRA mô hình 3B; có phản mẫu khó | 3.892 mẫu (3.509 train), LoRA 3B đạt 96,6% so với GPT-4o 79,4%; prompt suông thì hoặc hỏi thừa hoặc hỏi thiếu; bỏ phản mẫu khó thì rớt mạnh; đầu ra JSON `{"clarification": "CLEAR" hoặc câu hỏi}`; kappa 0,875 | (c), (d) | PDF |
| 2605.25831 | 2026 | Clarify, Abstain or Answer? (Belief-Augmented Generation) | Dùng K mẫu sinh của chính mô hình để quyết định hỏi lại, từ chối hay trả lời; không cần huấn luyện | Mô hình mặc định chỉ hỏi lại/từ chối ở khoảng 3% câu; trên AmbigQA Qwen3-14B từ 40,1 lên 58,8–63,8 (BAG+); chi phí K=10 lần sinh; tác giả nói vẫn khó tách "hỏi lại" khỏi "từ chối" | (c) | PDF |
| 2401.13594 | 2024 | Graph Guided QA Generation for Procedural QA | Sinh dữ liệu hỏi-đáp từ văn bản quy trình bằng đồ thị (AMR + đồ thị luồng hành động), có câu hỏi "bước kế/bước trước/thứ tự" | T5-base 0,22B F1 42,8, FLAN-T5-XL 49,3–54,0 (có paraphrase) so với GPT-3 42,1 và ChatGPT 41,6; độ phủ ngữ nghĩa quyết định hơn sự đa dạng cú pháp | (a), (d); sinh dữ liệu | PDF |
| 2508.11192 | 2025 | HowToDIV (Generating Dialogues from Egocentric Instructional Videos) | LLM biến danh sách bước thành hội thoại chuyên gia-người mới, mỗi bước nguyên tử một lượt; có lỗi người dùng | 507 hội thoại, 6.636 lượt; Gemma-3 4B: cho sẵn danh sách bước thì LLM-judge 4,10 so với 2,87 khi không cho; điểm giảm dần theo số lượt; hội thoại có lỗi người dùng điểm thấp hơn. Không có độ chính xác chỉ số bước (chưa xác minh) | (b); mẫu sinh dữ liệu | PDF |
| 2009.07690 | 2020 | Reasoning about Goals, Steps, and Temporal Ordering with wikiHow | 3 tác vụ chọn-đáp án trên wikiHow: suy bước từ mục tiêu, suy mục tiêu từ bước, sắp thứ tự hai bước | 112.505 bài; chỉ khoảng 40% bài được mô hình phân loại là có thứ tự; RoBERTa sắp thứ tự 0,835 so với người 0,975 | (a); cơ sở cảnh báo "không phải danh sách nào cũng có thứ tự" | PDF |
| 2404.04676 | 2024 | Order-Based Pre-training Strategies for Procedural Text Understanding | Dùng thứ tự bước làm tín hiệu giám sát (phân loại hoán vị, hồi quy embedding, Skip-Clip); đánh giá trên theo dõi thực thể | NPN-Cooking test 65,33 (Skip-Clip) so với 64,28 RoBERTa; ProPara trung bình 49,87 so với 45,72. Đánh giá theo dõi thực thể, không phải định vị bước | (a) chỉ gián tiếp | PDF |

Tìm thấy nhưng chưa đọc nội dung (chỉ đọc tóm tắt trong kết quả tìm kiếm, không nên coi là đã xác minh): 2502.17321 (trích quy trình từ hội thoại cho tác tử dịch vụ), 2310.03376 (khai thác văn bản quy trình bằng LLM), 2608.19861 (PolicyGuide cho tác tử tuân thủ chính sách).

Không xác minh được: bộ "Wizard of Tasks" (đề bài có nhắc). Công cụ không trả về bài này, nên không trích. Gần nhất đã xác minh là TacoBot (Alexa TaskBot) ở trên. Cũng không tìm thấy bài chuyên về "định vị bước trong văn bản quy trình" cho văn bản thuần: các kết quả về step grounding đều là video. Đây là khoảng trống tài liệu, nên đóng góp của dự án (chọn bước trong thủ tục hành chính tiếng Việt) khá mới, nhưng cũng nghĩa là không có số tham chiếu trực tiếp.

## 3. Rút ra từ tài liệu (chỉ phần có căn cứ trong bài đã đọc)

1. Mô hình nhỏ huấn luyện có giám sát vượt prompt suông các mô hình lớn khi nhiệm vụ hẹp và có cấu trúc: PFDial (0,5B đến 8B so với GPT-4o), ClariEdge (3B so với GPT-4o), Graph-guided PQA (T5-base so với GPT-3). Cả ba đều là dữ liệu sinh có cấu trúc từ nguồn đã biết đúng. Điều kiện này của ta chỉ đúng ở nhóm numbered.
2. Chuyển trạng thái đúng nhờ ràng buộc: PFDial cho thấy LLM mạnh vẫn "trượt" ở nhánh quyết định (GPT-4o 51,8%), và trạng thái lùi (quay về bước trước) hiếm nên cần đưa vào huấn luyện (440 mẫu PFDial-H gộp vào huấn luyện chính có hiệu quả hơn tinh chỉnh lần hai).
3. Mẹo biểu diễn: PFDial thấy dùng mã trạng thái giúp nhánh quyết định, nhưng làm giảm nhẹ nhánh tuần tự (định dạng B tốt nhất cho Decision Acc, kém hơn một chút ở Sequential Acc). Ta nên thử "chỉ số bước" so với "chỉ số + tên bước" như một ablation.
4. Hỏi lại phải được dạy tường minh: mô hình mặc định gần như không hỏi lại (3%, BAG); prompt thì lệch một phía (ClariEdge); phản mẫu khó là thành phần then chốt. Với ta, phản mẫu khó = câu trông mơ hồ nhưng ngữ cảnh đã nói rõ nhánh nào.
5. Tổng quát hóa sang thủ tục mới là rủi ro lớn: OR-ShARC cho thấy trên luật chưa thấy micro thấp hơn khoảng 22 điểm so với luật đã thấy (66,0 so với 88,1). Ta tách theo thủ tục (`split_by_procedure.py`), tức luôn ở chế độ "chưa thấy". PFDial có tập OOD và vẫn đạt cao, nhưng đó là lưu đồ sạch và lời người dùng do GPT-4o viết, không phải lời người dân thật.
6. Hội thoại có trạng thái thì điểm giảm theo số lượt (HowToDIV) và lỗi dồn lại (ABCD: phân loại ý định sai làm mặt nạ hành động che mất hành động đúng). Cần đo theo lượt và dùng chỉ số tích lũy (cascading).
7. Nhãn do LLM sinh vẫn có sai số: TOD-ProcBench ghi nhận tài liệu hướng dẫn do LLM tạo chỉ được người đánh giá là chính xác ở 82% hội thoại; ShARC có kappa 0,82 và tác giả gán tay còn đồng thuận 72,3%. Nghĩa là trần "đúng" của chính nhãn đã dưới 100%.
8. Thứ tự không phải lúc nào cũng có nghĩa: wikiHow chỉ có khoảng 40% bài có thứ tự (2009.07690). Gạch đầu dòng trong thủ tục có thể là liệt kê song song chứ không phải chuỗi.

## 4. Các phương án khả thi

Giả định chung: bản ghi thủ tục đã được truy hồi và đưa vào ngữ cảnh (đúng với nguyên tắc 1 của `docs/sft_design.md`); mô hình không học thuộc nội dung. Câu trả lời cho người dân được tạo sau, dựa vào chỉ số bước đã chọn và chép văn bản từ bản ghi.

### Phương án A. Phân loại chỉ số bước, một lượt (có cổng hỏi lại)

Ý tưởng: mô hình nhỏ đọc danh sách bước đã đánh số và lời người dân, trả JSON ngắn chứa nhánh, bước hiện tại, bước kế, hoặc quyết định hỏi lại.

Đầu vào (user message):
```
<thu_tuc ma="1.002421">
[Nhánh 0] (không nhãn)
Bước 1: Công dân ... lập 01 bộ hồ sơ gửi Ngân hàng Nhà nước chi nhánh Khu vực ...
Bước 2: Trong vòng 5 ngày làm việc ... cấp hoặc không cấp Giấy chấp thuận ...
</thu_tuc>
<hoi_thoai>
Người dân: Tôi nộp hồ sơ tuần trước rồi, giờ chưa thấy ai báo gì.
</hoi_thoai>
```
Đầu ra (assistant, giải mã bị ràng buộc theo lược đồ):
```
{"quyet_dinh":"TRA_LOI","nhanh":0,"buoc_hien_tai":2,"buoc_tiep":null}
```
hoặc, khi thủ tục nhiều nhánh mà lời người dân chưa đủ để chọn nhánh:
```
{"quyet_dinh":"HOI_LAI","cau_hoi":"Bạn đang làm thủ tục theo trường hợp nào: <nhãn nhánh A> hay <nhãn nhánh B>?"}
```
Quy ước giá trị: `buoc_hien_tai` thuộc {0 (chưa bắt đầu), 1..N, N+1 (đã xong)}; `buoc_tiep` là null khi hết bước; có thêm quyết định `KHONG_DU_THONG_TIN` để chuyển sang nhánh abstain đã có trong thiết kế SFT.

Kỹ thuật: có thể cắt giải mã chỉ cho phép số nguyên hợp lệ, hoặc lấy xác suất các chỉ số để có ngưỡng tin cậy (đề xuất kỹ thuật của tôi, tài liệu đã đọc không kiểm chứng riêng điểm này). ABCD dùng đầu phân loại với tập nhãn cố định; PFDial dùng sinh và đo khớp chính xác; cả hai đều khả thi.

Dữ liệu huấn luyện cần:
- Từ mỗi bước gốc của thủ tục dạng numbered (có nhãn tin cậy), sinh nhiều lời người dân khác nhau (đã làm xong bước k, đang làm bước k, đang chờ ở bước k, không biết nên làm gì tiếp), có kiểm tra không chép nguyên văn từ văn bản bước.
- Mẫu "chưa bắt đầu" và "đã xong" để chỉ số 0 và N+1 không bị bỏ trống.
- Mẫu hỏi lại cho thủ tục nhiều nhánh có nhãn nhánh (132 nhánh có nhãn theo thiết kế SFT), kèm phản mẫu khó (lời người dân đã nêu rõ trường hợp).
- Mẫu không đủ thông tin (ngữ cảnh bị cắt có chủ đích).
- Mẫu "lệch một bước" khó: cùng một câu ngoại cảnh nhưng khác thủ tục để bắt mô hình đọc nội dung chứ không dựa vị trí.

Ưu: đơn giản, đo chính xác theo chỉ số, dễ chạy thử nhanh trên mô hình nhỏ, trạng thái giải thích được. Nhược: một lượt, không giữ lịch sử ngoài những gì có trong hội thoại đưa vào; phụ thuộc mạnh vào nhãn bước.

### Phương án B. Theo dõi trạng thái nhiều lượt bằng JSON (kiểu DST / máy trạng thái)

Ý tưởng: con trỏ bước nằm ngoài mô hình (như TacoBot: mỗi bước là một trạng thái, có ngăn xếp để lùi) và mỗi lượt mô hình cập nhật trạng thái dựa trên trạng thái trước và lời mới (như FnCTOD: tách chọn nhánh rồi mới điền đối số).

Đầu vào:
```
<thu_tuc>...các bước đánh số...</thu_tuc>
<trang_thai_truoc>{"nhanh":null,"buoc_da_xong":[1],"buoc_hien_tai":2,"con_thieu":[]}</trang_thai_truoc>
<luot_moi>Người dân: Họ bảo hồ sơ thiếu giấy, tôi phải làm gì?</luot_moi>
```
Đầu ra:
```
{"trang_thai":{"nhanh":0,"buoc_da_xong":[1],"buoc_hien_tai":1,"con_thieu":["bo_sung_ho_so"]},
 "hanh_dong":"TRA_LOI_BUOC","buoc_dung_de_tra_loi":1}
```
Có hành động `QUAY_LAI`, `NHAY_BUOC`, `HOI_LAI`, `TIEP_TUC`, `NGOAI_PHAM_VI`. Dữ liệu huấn luyện cần: hội thoại nhiều lượt mô phỏng từ đường đi hợp lệ trong thủ tục (người dân tiến bước, hỏi chi tiết, bị trả hồ sơ phải quay lại, chen câu hỏi phụ), mỗi lượt gắn trạng thái đúng. Nhớ bổ sung bước lùi vì PFDial-H cho thấy nó hiếm và khó. Đánh giá theo chỉ số tích lũy kiểu ABCD.

Ưu: xử lý đúng "tôi đang ở đâu" qua nhiều lượt, quay lại, nhảy bước. Nhược: cần nhiều hội thoại tổng hợp, lỗi lan truyền giữa các lượt, test thật chưa có (eval dvc-arc-eval đa lượt chưa xem được, theo `sft_design.md`).

### Phương án C. Gán trạng thái từng bước (kiểu EMT / entailment)

Ý tưởng: thay vì chọn một chỉ số, mô hình gán nhãn cho mọi bước: `da_xong`, `hien_tai`, `sap_toi`, `chua_ro`; bước hiện tại và bước tiếp suy ra từ danh sách này. Với nhánh có điều kiện ("Trường hợp A/B"), điều kiện chưa rõ được đánh dấu để kích hoạt hỏi lại.

Đầu ra:
```
{"nhanh":0,"trang_thai_buoc":[{"buoc":1,"tt":"da_xong"},{"buoc":2,"tt":"hien_tai"},{"buoc":3,"tt":"sap_toi"}],
 "dieu_kien_chua_ro":[]}
```
Dữ liệu cần: nhãn từng bước suy ra tự động từ bước hiện tại gốc (các bước trước = đã xong), cộng gán tay cho điều kiện. Cơ sở: EMT cho thấy giám sát entailment từng câu luật cải thiện quyết định (71,36 so với 67,81 micro trên dev, cùng bộ ShARC); tuy nhiên bài toán đó khác (điều kiện hội đủ), nên đây là giả thuyết cần kiểm chứng, không phải kết quả đã biết.

Ưu: thông tin giám sát dày hơn, lỗi lệch một bước ít "tất cả hoặc không" hơn, dễ giải thích; Nhược: dài hơn, tốn token, cần chứng minh lợi ích so với A.

### Phương án bị loại (có lý do)

- Trích span: ShARC dùng span để tạo câu hỏi hỏi lại từ luật, nhưng ở ta bước đã được tách sẵn nên chọn chỉ số rẻ và chính xác hơn. Span chỉ có ích nếu muốn trích câu hỏi hỏi lại từ nhãn nhánh, khi đó dùng làm thành phần phụ.
- Sinh tự do toàn bộ câu trả lời không ràng buộc: PFDial và TOD-ProcBench cho thấy mô hình sinh tự do trượt khỏi quy trình hoặc sai định dạng; cũng trái nguyên tắc của dự án (nhãn bước không để LLM bịa).

## 5. Khuyến nghị

1. Làm phương án A làm lõi cho vòng đầu, chỉ trên nhóm numbered đủ điều kiện (bắt đầu từ Bước 1, không phải nhánh một bước), kèm cổng HOI_LAI và KHONG_DU_THONG_TIN gộp trong cùng một đầu ra JSON.
2. Dựng bộ đánh giá gán tay trước khi huấn luyện: khoảng 200–300 câu hỏi người dân thật hoặc viết tay, hai người gán độc lập, báo kappa, phân tầng theo số bước, vị trí bước (đầu/giữa/cuối), nhiều nhánh/một nhánh. Không dùng LLM sinh làm tập test duy nhất. Đây là điểm quan trọng nhất vì nhãn huấn luyện và nhãn test cùng từ bộ tách sẽ cho điểm cao giả.
3. Dữ liệu huấn luyện bắt đầu nhỏ (vài nghìn mẫu): PFDial cho thấy khoảng 800 mẫu đã vượt 90% ở 7B và lợi suất giảm sau khoảng 3.000, FnCTOD tối ưu ở 200 hội thoại mỗi miền. Hai con số này là trên dữ liệu và ngôn ngữ khác (tiếng Trung / tiếng Anh, nhiệm vụ sạch hơn); coi là gợi ý quy mô, chưa phải dự báo cho tiếng Việt, và chưa có bằng chứng nào trong tài liệu đã đọc về hiệu năng mô hình nhỏ trên tiếng Việt cho tác vụ này.
4. Mở rộng sang phương án B ở vòng hai nếu cần hội thoại nhiều lượt; giữ con trỏ bước ngoài mô hình để kiểm soát và ghi nhật ký.
5. Phương án C làm ablation nhỏ (có/không giám sát từng bước) khi đã có A chạy được.
6. Hỏi lại: huấn luyện tường minh với phản mẫu khó (ClariEdge) thay vì chỉ prompt; không dựa vào hành vi mặc định của mô hình (BAG: chỉ khoảng 3%). Nếu có tài nguyên suy luận, BAG là baseline không cần huấn luyện để so sánh, nhưng tốn K lần sinh.
7. Câu trả lời cuối cho người dân sinh sau khi đã chọn chỉ số; nội dung số tiền, ngày, mã, cơ quan chép từ bản ghi và kiểm bằng bộ kiểm chứng sẵn có trong `sft_design.md`.

## 6. Đánh giá đúng-bước

Chỉ số chính (đo trên tập gán tay, báo theo từng nhóm strategy và theo số bước):
- Độ chính xác bước hiện tại (exact index).
- Độ chính xác bước kế (next-step accuracy), tính riêng vì "đang ở bước k" và "việc cần làm tiếp" dễ nhầm với nhau.
- Lệch một bước: tỷ lệ |dự đoán - đúng| = 1, tách "quá sớm" (dự đoán nhỏ hơn) và "quá muộn" (dự đoán lớn hơn); độ chính xác chấp nhận trong ±1 chỉ báo cạnh exact chứ không thay.
- Sai số chỉ số trung bình chuẩn hóa theo số bước.
- Độ chính xác chọn nhánh (với thủ tục nhiều nhánh).
- Cổng hỏi lại: precision, recall, F1 của quyết định hỏi lại, kèm tỷ lệ hỏi thừa và hỏi thiếu (ClariEdge chỉ ra cả hai thiên lệch); chất lượng câu hỏi (khớp nhãn nhánh) đo bằng khớp tập nhánh được nêu.
- Chất lượng abstain.
- Nhiều lượt: độ chính xác theo từng lượt và chỉ số tích lũy kiểu ABCD (phần trăm lượt còn lại dự đoán đúng, tính trung bình).
- Baseline bắt buộc: chọn ngẫu nhiên, luôn bước 1, luôn bước giữa, chọn theo khớp từ vựng (TF-IDF/BM25 giữa lời người dân và văn bản bước), prompt suông LLM lớn.
- Thống kê: khoảng tin cậy bootstrap theo nhóm thủ tục (vì tách theo thủ tục), vì các mẫu cùng thủ tục không độc lập.

## 7. Rủi ro, đặc biệt nhãn bước nhiễu ở nhóm bullet/paragraph

1. Nhãn là đầu ra của bộ tách, không phải sự thật khách quan. Ở bullet (1.666 nhánh, trung bình 5,19 bước, tối đa 46) và paragraph (317 nhánh, tối đa 24), "bước" là dòng hoặc câu; một bước thật có thể bị tách làm nhiều, hoặc nhiều ý song song bị coi là chuỗi. Trên wikiHow chỉ khoảng 40% bài có thứ tự (2009.07690), nên không được giả định danh sách nào cũng có nghĩa "bước kế". Một mẫu bullet tôi đã xem (thủ tục 2.002418) có Bước 3 mở đầu "Trường hợp ..." là điều kiện lồng, không phải hành động tiếp theo; một mẫu không đủ để kết luận tỷ lệ.
2. Huấn luyện trên nhãn nhiễu sẽ dạy mô hình bắt chước bộ tách (ví dụ ưu tiên vị trí) thay vì hiểu nội dung. Với danh sách dài, lệch một bước càng dễ xảy ra. Giảm thiểu: vòng đầu chỉ dùng numbered; kiểm tay ngẫu nhiên 100 mẫu bullet và 100 mẫu paragraph, hai người gán "thứ tự có nghĩa" và "mỗi dòng là một hành động", báo kappa, rồi mới quyết định có đưa nhóm nào vào hay chỉ dùng cho `what_is`/`field_qa`.
3. Đánh giá vòng tròn: nếu cả train và test lấy nhãn từ cùng bộ tách thì điểm cao chỉ chứng minh mô hình khớp bộ tách. Giảm thiểu: tập test gán tay (mục 5), báo cáo tách riêng theo strategy.
4. Kiểm định bằng "model chấm độc lập" (theo `sft_design.md`) có thể cùng mắc lỗi với mô hình sinh. TOD-ProcBench gợi ý sai số khoảng 18% ở tài liệu do LLM tạo (82% được người xác nhận chính xác); nên kiểm tay một mẫu của chính nhãn lọc.
5. Ngữ nghĩa nhãn "bước hiện tại": người dân nói "tôi đã nộp hồ sơ" có thể là vừa xong bước 1 hoặc đang ở bước 2. Phải quy ước một lần (đề xuất: bước hiện tại = bước tiếp theo người dân hoặc cơ quan phải thực hiện) và ghi trong hướng dẫn gán nhãn; không quy ước thì lệch một bước sẽ chiếm lỗi.
6. Rò rỉ từ vựng: lời người dân sinh từ văn bản bước dễ chép nguyên cụm từ, mô hình học khớp từ khóa chứ không hiểu tình huống (ShARC ghi nhận người gán nhãn có xu hướng tái dùng từ trong luật). Giảm thiểu: lọc theo độ chồng từ, cho phép paraphrase đời thường, so với baseline TF-IDF.
7. Nhánh: 113 thủ tục nhiều nhánh, chỉ 132 nhánh có nhãn, một số nhánh trống nhãn (ví dụ `1.014257`); chưa có nhãn thì không sinh được câu hỏi hỏi lại tốt và không đánh giá được chọn nhánh. Phương án tạm: loại khỏi mẫu hỏi lại, hoặc tự đặt nhãn từ câu đầu của nhánh rồi gán tay.
8. Tổng quát hóa: tách theo thủ tục tương đương chế độ "luật chưa thấy" (OR-ShARC: chênh khoảng 22 điểm giữa đã thấy và chưa thấy). Đừng so điểm của ta với con số ID của PFDial.
9. Các nhánh hiếm cần đại diện: bước lùi (quay về bước trước, bị trả hồ sơ) và người dân nói về việc của cơ quan; PFDial-H cho thấy nếu không đưa vào huấn luyện thì mô hình xử lý kém.
10. Giới hạn nguồn: các số trong bảng là của dữ liệu tiếng Anh/Trung; chưa có bài đã đọc nào kiểm tra mô hình nhỏ trên tác vụ tương tự bằng tiếng Việt. Mọi giả thuyết về quy mô dữ liệu và mô hình cần thử nghiệm riêng.
11. Giới hạn của chính nghiên cứu này: chỉ dùng công cụ alphaXiv (arXiv), nên bỏ sót công trình chỉ có ở ACL Anthology hoặc nơi khác (bao gồm bộ Wizard of Tasks và bài tương ứng chưa xác minh được); một số bài đọc chỉ qua các trang PDF mà công cụ lọc trả về, không toàn bộ phụ lục.
