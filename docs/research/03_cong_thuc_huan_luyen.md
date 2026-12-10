# 03. Công thức huấn luyện và dữ liệu cho trợ lý thủ tục dịch vụ công

Phạm vi: mô hình nền, dạng mô hình (SFT / bộ phân loại-rerank dùng encoder / chọn bằng sinh), sinh dữ liệu tổng hợp có kiểm chứng, huấn luyện chống bịa và biết từ chối, ước lượng chi phí trên Kaggle 2×T4. Không bàn chi tiết retrieval và hội thoại đa lượt (agent khác phụ trách).

Quy ước độ tin cậy dùng xuyên suốt:
- **[Đã đọc]**: nội dung bài được công cụ alphaXiv trả về và tôi đã đọc đoạn liên quan (trích số liệu từ bảng/đoạn đó).
- **[Suy luận của tôi]**: suy ra từ bằng chứng, bài báo không nói thẳng.
- **[Ước lượng của tôi]**: số tính từ giả định ghi ở Mục 4, không phải số từ bài báo.
- **[Chưa xác minh]**: kiến thức chung của tôi hoặc điều chỉ thấy tiêu đề, chưa đọc nội dung.

Lưu ý nguồn: một số bài dưới đây có ngày 2026 (ví dụ 2609.14579, 2606.32002, 2610.30970) là bản tiền ấn hoặc mới công bố, chưa qua thời gian kiểm chứng của cộng đồng. Số liệu của chúng chỉ nên xem là gợi ý hướng thiết kế.

---

## 1. Tóm tắt và khuyến nghị (đọc phần này trước)

1. **Mô hình nền**: dùng họ **Qwen3 dạng dense** (4B làm mô hình chính, 1.7B để thử nhanh, 8B nếu còn quỹ giờ GPU), chạy QLoRA. Lý do: báo cáo Qwen3 xác nhận có tiếng Việt trong tập 119 ngôn ngữ, giấy phép Apache 2.0, có bảng điểm riêng cho tiếng Việt. Cảnh báo: điểm tiếng Việt của Qwen3 4B/8B (chế độ không suy luận) thấp hơn Gemma-3-27B-IT trên 4 bộ kiểm tra được báo cáo, và trên bài đánh giá tiếng Việt khác (SEA-HELM) Gemma-2-9B-IT lại hơn Qwen2.5-7B-Instruct. Không có họ nào thắng áp đảo, nên **phải chọn bằng tập dev tự xây** chứ không chọn theo bảng xếp hạng chung.
2. **Dạng mô hình**: bước "chọn đúng bước hiện tại" là bài toán chọn trong tập đóng nhỏ (một thủ tục thường có vài bước). Nên làm **bộ so sánh encoder (cross-encoder, chấm từng lựa chọn) làm mốc rẻ**, và so với **SFT sinh có định dạng** (xuất `{thu_tuc, buoc, tra_loi}`). Bằng chứng về encoder chỉ từ tiếng Anh và lĩnh vực khác, nên không thể khẳng định bên nào thắng; cần thử.
3. **Công thức đề xuất làm trước** (Công thức A+C ở Mục 5): SFT kiểu **RAFT rút gọn** (1 thủ tục đúng + vài thẻ thủ tục gây nhiễu lấy từ thủ tục có thật gần nhất, một phần mẫu bỏ thủ tục đúng để dạy từ chối), thêm mẫu hỏi lại và từ chối **định nghĩa theo ngữ cảnh** chứ không theo kiến thức của mô hình, rồi hiệu chỉnh ngưỡng từ chối lúc suy luận.
4. **Dữ liệu**: sinh có neo vào từng bước (mỗi câu hỏi gắn với một bước cố định), kiểm vòng đi-vòng-về bằng mô hình khác họ, **không dùng câu eval làm mẫu few-shot** cho bước sinh, đo độ chồng từ với văn bản gốc, và đặt **tập thử có câu hỏi do người thật viết** làm thước đo cuối. Câu sinh từ văn bản dài và đầy đủ hơn câu người dân thật, dễ làm điểm bị thổi phồng (Mục 3(c)).
5. **Chi phí** [Ước lượng của tôi]: Công thức A với Qwen3-4B, 8 nghìn mẫu, 2 epoch, khoảng 32 triệu token → khoảng 12 giờ trên 2×T4 (khoảng dao động rộng, 8–24 giờ), tức 1–2 phiên Kaggle. Phải đo thông lượng thật ở 50 bước đầu trước khi cam kết.

---

## 2. Bảng bài báo đã đọc

| # | arXiv | Năm | Đóng góp chính | Số liệu đọc được | Dùng cho |
|---|---|---|---|---|---|
| 1 | 2403.10131 | 2024 | **RAFT**: SFT cho RAG trong miền cố định; mỗi mẫu gồm câu hỏi, tài liệu đúng (D*) và k tài liệu gây nhiễu; một phần (1−P) mẫu bỏ tài liệu đúng; đáp án dạng chuỗi lập luận có trích nguyên văn | Cấu hình dùng: 1 tài liệu đúng + 4 gây nhiễu. Bỏ chuỗi lập luận (CoT) làm giảm: HotpotQA 35,28 → 25,62; HuggingFace 74,00 → 59,07; PubMed 73,30 → 68,30 (riêng Torch Hub tăng 84,95 → 86,56 khi bỏ CoT). Tỷ lệ P tối ưu thay đổi theo bộ dữ liệu (40%, 60%, 100% trong Hình 5; văn bản cũng nêu P=80% có lợi). Chỉ huấn luyện với tài liệu đúng thì kém hơn khi test top-k | Công thức huấn luyện A, tỷ lệ P và số gây nhiễu |
| 2 | 2505.10792 | 2025 | **Finetune-RAG**: SFT với mẫu có chunk đúng và chunk giả mạo cạnh nhau, dạy mô hình chỉ dùng chunk đúng | 1.653 mẫu, Llama-3.1-8B-Instruct, 20 bước, batch 64, lr 2e-5, bf16, GPU H100; độ chính xác (GPT-4o chấm) 76,97% → 98,18% (định dạng thường), 78,79% → 96,97% (XML). Chunk giả do GPT-4o sinh nên có thể lệch phân phối so với lỗi truy hồi thật (tác giả nêu) | Số mẫu tối thiểu để đổi hành vi; ý tưởng chunk gây nhiễu "gần đúng" |
| 3 | 2305.14314 | 2023 | **QLoRA**: NF4, lượng tử hóa kép, paged optimizer; LoRA trên **mọi lớp tuyến tính** mới khớp độ chính xác 16-bit | Cơ sở 7B ở 4-bit chiếm 5.048 MB; tổng bộ nhớ 7B là 6,9 GB (batch 1, dài 512). LoRA r=64, α=16, lr 2e-4 (7B/13B), batch 16, dropout 0,1; chất lượng dữ liệu quan trọng hơn kích thước (9 nghìn mẫu OASST1 hơn 450 nghìn mẫu FLAN v2 trên chatbot); chỉ tính loss phần đáp án tốt hơn tính cả câu hỏi (MMLU trung bình 38,6 so với 37,5) | Cấu hình QLoRA, bộ nhớ |
| 4 | 1906.05416 | 2019 | **Sinh QA tổng hợp có nhất quán vòng đi-vòng-về**: sinh đáp án A từ ngữ cảnh C, sinh câu hỏi Q từ (C, A), dự đoán lại A' từ (C, Q), giữ nếu A = A' | Kiểm tay: trong 46 mẫu nhất quán có 39% đúng, trong 44 mẫu bị loại chỉ 16% đúng (mẫu nhỏ). Có lọc cho EM cao hơn không lọc (Hình 1, không có số). 3 triệu mẫu SQuAD2: EM dev 78,7 → 80,1 | Bộ lọc kiểm chứng dữ liệu |
| 5 | 2311.09677 | 2023 (bản 2024) | **R-Tuning**: chia dữ liệu thành "chắc" và "không chắc" theo việc mô hình tự trả lời đúng hay sai, gắn "I am sure/unsure" rồi tinh chỉnh | Tỷ lệ từ chối trên câu không trả lời được: 87,3–99,2% so với 0,96–34,8% của mô hình thường (OpenLLaMA-3B, LLaMA-7B/13B). Chạy trên A100-40GB, lr 2e-5, 1 epoch. Thiết kế cho **closed-book** (Finetune-RAG nêu rõ) | Cơ sở lý thuyết từ chối; giới hạn khi có RAG |
| 6 | 2509.01476 | 2025 | Hỏi RALM có "biết mình không biết" không; so R-Tuning với **ICFT** (tinh chỉnh có cả ngữ cảnh đúng và nhiễu, đáp án là câu trả lời hoặc từ chối tùy trạng thái tri thức) | Qwen-2.5-7B, khi toàn bộ 10 ngữ cảnh nhiễu (0p10n): tỷ lệ từ chối nhầm (OR) thường 0,355, R-Tuning **0,678**, ICFT(n) 0,270; độ chính xác tổng (OAcc) thường 0,290, R-Tuning 0,457, ICFT(n) 0,620. Khi có 1 ngữ cảnh đúng (1p9n): OAcc thường 0,863, R-Tuning 0,830, ICFT(n) 0,787 (từ chối làm giảm chính xác khi ngữ cảnh đúng) | Thiết kế mẫu từ chối trong RAG; đo từ chối nhầm |
| 7 | 2609.14579 | 2026 | So **câu hỏi tổng hợp** sinh từ kho văn bản và **câu hỏi thật** (khảo sát sinh viên) cho chatbot hành chính của một khoa đại học (tiếng Ba Lan/Anh; không phải tiếng Việt) | 1.851 câu tổng hợp so với 322 câu thật. Độ dài trung bình 15,7 so với 6,8 từ. Câu thật dồn vào 53 nguồn so với 165. 49% câu thật không gắn được với một tài liệu tĩnh (cần từ chối/chuyển người). Hit@5 giảm 0,82–0,90 → 0,53–0,55; cấu hình tốt nhất trên bộ tổng hợp lại sụt mạnh nhất (ΔHit@5 −0,369) | Nguy cơ thiên lệch dữ liệu sinh; cần bộ thử câu thật |
| 8 | 2606.32002 | 2026 | **Self-Study Reconsidered**: sinh QA từ tài liệu không đồng đều (bão hòa sớm, dồn vào đoạn "nổi bật", bị định dạng/markup kéo lệch) và mô hình trả lời nghe theo câu giống chỉ thị nằm trong văn bản | Qwen3-4B tạo ra tương tác "có nền" 70,9% (Cartridges), 74,7% (LongHealth), 94,7% (QASPER); Qwen3-32B 86,8/88,2/95,5%. Biểu ngữ "MOST IMPORTANT PASSAGE" nâng tỷ lệ câu hỏi nhắm vào đoạn đó từ 25,2% lên 36,3%. Gắn câu hỏi với mục tiêu cố định giảm thiên lệch; lọc đoạn giống chỉ thị giảm tuân thủ trung bình 88% → 13% | Quy trình sinh có neo vào bước; làm sạch văn bản gốc |
| 9 | 2403.02715 | 2024 | Tinh chỉnh LLaMA-2/Mixtral/Gemma bằng QLoRA cho tiếng Việt và bộ đánh giá 10 kịch bản, 31 chỉ số | URA-LLaMa tinh chỉnh bằng 6 A100-80GB khoảng **867 giờ**; GemSUra/MixSUra 4 A100-80GB khoảng 289 giờ. Kết luận: chất lượng dữ liệu tinh chỉnh quyết định, mô hình lớn có thể thiên lệch và kém hiệu chuẩn hơn | Cho thấy tiền huấn luyện tiếp tục tiếng Việt vượt quá nguồn lực; hướng dùng mô hình có sẵn |
| 10 | 2512.14554 | 2025 (bản 2026) | **VietLegal**: 10.450 mẫu pháp luật tiếng Việt, 22 tác vụ, 23 mô hình | Qwen2.5-7B-Instruct: tác vụ 2.1 là 85,37; Llama-3.1-8B 74,11; Gemma-2-9B 79,45; SeaLLMs-v3-7B 76,28. Tác vụ 1.1: 50,40 / 55,88 / 52,94 / 62,23. Dự đoán điều luật từ câu hỏi ngắn (tác vụ 3.1) khó: tốt nhất 59,83%. Không có mô hình 7–9B nào luôn dẫn đầu | Chọn mô hình nền; cho thấy mô hình nhỏ yếu ở suy luận pháp lý |
| 11 | 2504.05747 | 2025 | **SEA-LION**: tiền huấn luyện tiếp tục và hậu huấn luyện cho tiếng Đông Nam Á từ Llama-3.1-8B và Gemma-2-9B, MIT | SEA-HELM tiếng Việt (NLU/NLG/NLR/NLI), mô hình instruct: Gemma-2-9B-IT 59,86; Qwen2.5-7B-Instruct 53,46; Llama-3.1-8B-Instruct 51,31; SeaLLMs-v3-7B-Chat 48,50; Gemma-SEA-LION-9B-IT 64,93. MT-Bench tiếng Việt: Gemma-2-9B-IT 68,37; Qwen2.5-7B 66,80; Llama-3.1-8B 57,59. Chi phí: 200 tỷ token CPT, hậu huấn luyện 1.024–1.350 giờ H100 | Chọn mô hình nền; phạm vi nguồn lực không với tới |
| 12 | 2505.09388 | 2025 | **Qwen3**: dense 0,6B–32B và MoE; 36 nghìn tỷ token, 119 ngôn ngữ; Apache 2.0; chế độ suy luận/không suy luận trong một mô hình | Bảng riêng cho tiếng Việt (trung bình MLogiQA, INCLUDE, MT-AIME24, PolyMath), chế độ không suy luận: Qwen3-4B 38,3; Qwen3-8B 38,4; Qwen3-14B 43,2; Gemma-3-27B-IT 45,2; Qwen2.5-72B 44,8. Chế độ suy luận: 4B 58,6; 8B 63,5. Belebele nhóm Austroasiatic (Việt, Khmer): Qwen3-4B 74,0; Gemma-3-4B-IT 71,0; Qwen3-14B 81,5; Gemma-3-12B-IT 83,0; Qwen2.5-3B 56,8. Ngữ cảnh 4B/8B: 128K | Mô hình nền chính |
| 13 | 2610.30970 | 2026 | **Joint or Per-Option?**: encoder nhỏ cho quyết định tập đóng; so đọc chung các lựa chọn và chấm từng lựa chọn | Chấm từng lựa chọn (khởi tạo từ reranker) hơn đọc chung +0,058 điểm kỹ năng ở cùng số bước, +0,028 ở cùng lượng tính toán; tốn thêm 5–13 lần lượt qua encoder. Đổi thứ tự lựa chọn làm đổi 12–23% đáp án của encoder đọc chung, 0 với chấm từng lựa chọn. **Chỉ tiếng Anh**; mô hình quá tự tin ở tác vụ mới | Dạng mô hình (b); mốc encoder |

### Đã thấy trong kết quả tìm kiếm nhưng chưa đọc nội dung (không dùng làm bằng chứng)
Chỉ thấy tiêu đề và đoạn tóm tắt của công cụ: PhoGPT 2311.02945 (tóm tắt nêu PhoGPT-4B, trong khi bài 2403.02715 nhắc PhoGPT 7B5; hai nguồn lệch kích thước, cần kiểm tra trước khi dùng), Gemma 3 2503.19786, Qwen2.5 2412.15115, InPars 2202.05144, Promptagator 2209.11755, SimRAG 2410.17952, Glance 2610.40454 ("bộ sinh tự làm reranker"), TruthRL 2509.25760. Nên đọc InPars/Promptagator nếu muốn dựng câu hỏi để huấn luyện bộ truy hồi/xếp hạng (ngoài phạm vi bản này).

---

## 3. Phân tích theo từng câu hỏi

### (a) Chọn mô hình nền ≤ ~8B

| Ứng viên | Bằng chứng tiếng Việt đã đọc | Ghi chú cho T4 |
|---|---|---|
| **Qwen3-4B / 8B / 1.7B** | Nằm trong 119 ngôn ngữ, có bảng tiếng Việt riêng [Đã đọc, bài 12]. Không suy luận: 4B 38,3, 8B 38,4 (thấp hơn Gemma-3-27B 45,2, nhưng bốn bộ này thiên về suy luận/toán, không phải đọc hiểu thủ tục) | Apache 2.0 [Đã đọc]. 4B ở 4-bit khoảng 2,5–3 GB trọng số [Ước lượng của tôi theo QLoRA: 7B là 5.048 MB]. Từ vựng 151.669 token [Đã đọc] nên bộ nhớ logit lớn (Mục 4) |
| **Qwen2.5-7B-Instruct** | VietLegal: khá ở trích xuất/phân loại (85,37 ở tác vụ 2.1), kém hơn ở tác vụ 1.1 (50,40 so với 62,23 của SeaLLMs-v3-7B). SEA-HELM tiếng Việt: 53,46 [Đã đọc, bài 10, 11] | Họ cũ, Qwen3 là kế nhiệm; chỉ giữ làm mốc so sánh |
| **Gemma-2-9B-IT** | SEA-HELM tiếng Việt 59,86, MT-Bench tiếng Việt 68,37, tốt nhất trong các mô hình instruct cùng cỡ ở bài 11 [Đã đọc]. VietLegal: 79,45 ở tác vụ 2.1 | 9B nặng cho T4 với QLoRA. Việc Gemma chạy ổn ở fp16 (không bf16) **[Chưa xác minh]**: nhiều báo cáo cộng đồng nói có tràn số, cần thử |
| **Llama-3.1-8B-Instruct** | Thấp hơn Gemma-2-9B ở SEA-HELM tiếng Việt (51,31 so với 59,86); trong VietLegal có tác vụ mạnh, có tác vụ yếu [Đã đọc] | Điểm mạnh là hệ sinh thái công cụ; giấy phép không đọc từ bài, **[Chưa xác minh]** |
| **SeaLLMs-v3-7B, Sailor2-8B, SEA-LION** | Có trong bảng của bài 10, 11. SeaLLMs-v3-7B hơn ở một số tác vụ nhận diện pháp luật (62,23) nhưng không dẫn đầu | Bản đã hậu huấn luyện sẵn; có thể là điểm khởi đầu nếu cần, nhưng giấy phép từng bản phải kiểm |
| **Gemma-3 (4B/12B)** | Chỉ thấy số liệu như mô hình so sánh trong báo cáo Qwen3: Belebele nhóm Austroasiatic Gemma-3-4B-IT 71,0 so với Qwen3-4B 74,0 [Đã đọc] | Không đọc báo cáo Gemma 3 nên không nói gì thêm |

Kết luận cho (a):
- Không có bằng chứng đo trực tiếp trên bài toán "chọn đúng thủ tục/bước" bằng tiếng Việt cho bất kỳ mô hình nào. Mọi bảng ở trên là điểm của bài khác (pháp luật, NLU, toán), nên chỉ để **lọc ứng viên**. Chọn thật cần chạy 2–3 ứng viên (Qwen3-4B, Qwen3-8B hoặc Gemma-2-9B, Qwen2.5-7B) cùng một công thức trên tập dev.
- Tiền huấn luyện tiếp tục tiếng Việt không khả thi: 867 giờ A100-80GB (bài 9) và 1.024–1.350 giờ H100 (bài 11).
- Với Qwen3, dùng **một chế độ duy nhất (không suy luận)** và cùng khuôn mẫu chat khi huấn luyện lẫn suy luận. Chế độ kép là tính năng đã xác minh trong báo cáo; còn việc LoRA có làm hỏng chế độ suy luận hay không là **[Chưa xác minh]** (không cần cho bài toán này nếu ta không dùng suy luận).

### (b) SFT, bộ phân loại/rerank encoder, hay chọn bằng sinh

Bài toán có hai phần khác bản chất:
1. **Chọn thủ tục** trong kho ~3,9 nghìn (phần truy hồi và rerank, agent khác lo): bài toán xếp hạng lớn.
2. **Chọn bước** trong một thủ tục (vài lựa chọn) và viết câu trả lời: bài toán tập đóng nhỏ cộng với sinh văn bản.

| Hướng | Ưu | Nhược | Bằng chứng |
|---|---|---|---|
| **SFT sinh có định dạng** (xuất JSON `{thu_tuc, buoc, tra_loi}` rồi diễn giải) | Một mô hình lo cả chọn bước, hỏi lại, từ chối, diễn đạt; khớp thiết kế `sft_design.md` | Chọn bước bằng sinh có thể sai thứ tự/số; cần đo riêng độ chính xác bước | RAFT (bài 1), Finetune-RAG (bài 2) chỉ chứng minh cho QA đọc hiểu, không cho chọn bước |
| **Encoder chấm từng lựa chọn** (cross-encoder, mỗi bước là một lựa chọn) | Rất rẻ lúc suy luận; nhất quán với thứ tự lựa chọn; xuất điểm hiệu chuẩn được | Không tự sinh câu hỏi làm rõ; phải ghép với bộ sinh; encoder tiếng Việt cần chọn (xem dưới) | Bài 13: chấm từng lựa chọn hơn đọc chung khi khởi tạo từ reranker (+0,028 cùng tính toán); **tiếng Anh, lĩnh vực khác, mẫu nhỏ (32M)** |
| **Chọn bằng sinh có ràng buộc** (mô hình sinh chỉ cho phép một số token là chỉ số bước, đọc xác suất) | Không cần mô hình thứ hai; có thể lấy xác suất để đặt ngưỡng từ chối/hỏi lại | Nhạy với thứ tự và cách trình bày lựa chọn: bài 13 đo các LLM nhỏ đọc đáp án dạng chữ cái, 67–76% đáp án đổi khi đảo thứ tự (Qwen3-0.6B, Gemma-3-1B; zero-shot, chưa tinh chỉnh) | Cần thử sau tinh chỉnh |

Khuyến nghị (b) [Suy luận của tôi]: dựng **encoder chấm từng lựa chọn làm mốc** cho bước (chi phí khoảng 2 giờ GPU, Công thức B ở Mục 5) và so với SFT sinh trên cùng tập dev; quyết định theo độ chính xác bước và tỷ lệ hỏi lại đúng lúc. Các thứ tự bước trong thủ tục có nghĩa (bước 1 trước bước 2), nên **không xáo trộn thứ tự bước** khi huấn luyện; chỉ xáo trộn thứ tự **thẻ thủ tục gây nhiễu**. Encoder ứng viên về mặt đa ngôn ngữ: BGE-M3 xuất hiện làm mô hình nhúng trong bài 7, nhưng việc dùng làm cross-encoder khởi tạo hay có bản reranker cùng họ phù hợp tiếng Việt là **[Chưa xác minh]**; cần kiểm tra các điểm kiểm tra đa ngôn ngữ trước khi dựng.

### (c) Sinh dữ liệu tổng hợp có kiểm chứng và nguy cơ

**Quy trình đề xuất** (dựa trên bài 4, 8, 7 và `sft_design.md`):

1. **Neo vào đích cố định**: mỗi mẫu `current_step` bắt đầu từ một bước k đã có nhãn từ bộ tách (`parse_steps.py`), sinh lời người dân mô tả tình trạng đứng ở bước k mà **không nêu số bước và hạn chế lặp cụm từ của bước**. Bài 8 cho thấy nếu để mô hình tự chọn chỗ hỏi, câu hỏi dồn vào đoạn nổi bật và theo định dạng; gắn với mục tiêu cố định làm giảm lệch này.
2. **Kiểm vòng đi-vòng-về** (bài 4): một mô hình **khác họ** với bộ sinh nhận (bản ghi thủ tục, lời người dân) và dự đoán bước; giữ mẫu nếu dự đoán khớp k. Bài 4 báo cáo trong 46 mẫu nhất quán có 39% đúng, 44 mẫu bị loại có 16% đúng [Đã đọc, mẫu nhỏ, bài toán trích đoạn tiếng Anh]. Áp sang tiếng Việt và chọn bước là phép suy rộng của tôi.
3. **Dữ liệu từ chối và hỏi lại**: mẫu mà hai bộ kiểm chứng không đồng thuận giữa các bước kề nhau là ứng viên tự nhiên cho loại `clarify` (đây là gợi ý của tôi, bài báo không làm vậy).
4. **Kiểm số liệu** (như `sft_design.md`): số tiền, số ngày, mã, tên cơ quan trong đáp án phải xuất hiện nguyên văn trong bản ghi.
5. **Làm sạch văn bản gốc** trước khi sinh: bài 8 cho thấy tàn dư định dạng/markup bị chọn làm câu hỏi với tỷ lệ 55–94% tùy mô hình và bộ dữ liệu, và câu giống chỉ thị trong văn bản bị mô hình tuân theo (88% → 13% sau khi lọc). Kho thủ tục lấy từ trang web nên có thể chứa tàn dư như vậy.
6. **Bảng, danh sách** (phí, thành phần hồ sơ): bài 8 (Phụ lục C) cho thấy trên bảng dày dữ kiện chỉ prompt "hỏi một dữ kiện" giữ được 99,5% câu có nền, còn prompt tóm tắt/cấu trúc/ý tưởng sinh bịa 47,8–90,4%. Với các trường `fees`, `profile_components` nên dùng prompt hỏi dữ kiện theo từng dòng.

**Nguy cơ chính**

| Nguy cơ | Bằng chứng | Biện pháp |
|---|---|---|
| **Câu hỏi sinh quá giống văn bản nguồn, dài và đầy đủ hơn người thật nên dễ hơn** | Bài 7: tổng hợp 15,7 từ so với thật 6,8 từ; Hit@5 giảm 0,82–0,90 → 0,53–0,55; cấu hình hybrid tốt nhất trên bộ tổng hợp lại sụt nhiều nhất (bối cảnh: chatbot đại học, không phải tiếng Việt, nên mức giảm chỉ mang tính tham khảo) | Đo độ dài và độ chồng n-gram giữa câu hỏi và bước nguồn, ép phân phối về gần câu thật (ngắn, khẩu ngữ, thiếu chủ ngữ, có thể không dấu); lập **bộ thử 50–150 câu do người dân/cán bộ thật viết** theo khuyến nghị 50–100 câu của bài 7; báo cáo điểm trên hai bộ riêng |
| **Lọc vòng đi-vòng-về thiên về câu dễ** | [Suy luận của tôi] Bài 4 không đo hiệu ứng này; câu mà bộ kiểm chứng đoán đúng dễ là câu có từ khóa trùng | Giữ một phần mẫu khó đã được người kiểm; phân tầng theo độ chồng từ; so điểm có/không lọc |
| **Phủ không đều** | Bài 8: độ phủ bão hòa sớm, các seed khác nhau hội tụ về cùng vùng | Cố định số câu mỗi bước; không sinh thêm mù quáng khi đã bão hòa |
| **Rò rỉ giữa train và test** | `sft_design.md` đã tách theo thủ tục và loại thủ tục có trong eval; [Suy luận của tôi] nhiều thủ tục là bản trùng nội dung giữa các cấp/cơ quan nên tách theo `formality_id` chưa đủ | Gom nhóm theo `content_hash`/độ tương đồng (MinHash) trước khi tách; không đưa câu eval vào ví dụ few-shot hay prompt của bộ sinh |
| **Hồi quy do dùng chính đầu ra làm dữ liệu** | Bài 8 nhắc hiện tượng sụp mô hình khi huấn luyện lặp bằng đầu ra mô hình (trích dẫn từ bài khác, chưa kiểm chứng) | Chỉ một vòng sinh; đáp án luôn bám trường gốc |
| **Nhãn bước sai ở nhóm `bullet`/`paragraph`** | `sft_design.md` | Vòng đầu chỉ dùng `numbered` (1.916 thủ tục) |
| **Phụ thuộc bộ sinh/chấm** | Bài 8: bộ sinh nhỏ hơn có tỷ lệ "không có nền" cao hơn (Qwen3-4B 13,3% so với 11,8% của Qwen3-32B ở Cartridges, riêng LongHealth 10,2% so với 2,9%) | Dùng bộ sinh lớn hơn; kiểm giấy phép điều khoản của dịch vụ nếu dùng API đóng để sinh dữ liệu huấn luyện **[Chưa xác minh]** |

Ghi chú về eval: theo `sft_design.md`, 19/100 câu eval trỏ tới thủ tục không có trong kho. Đây là **nguồn tự nhiên cho ca "không tìm thấy"** khi đánh giá (không dùng làm dữ liệu huấn luyện).

### (d) Chống bịa và biết từ chối

Bằng chứng gom lại:
- RAFT: dạy bằng tài liệu gây nhiễu cùng một phần mẫu **không có tài liệu đúng** làm tăng độ bền với top-k; đáp án có trích nguyên văn và CoT giúp (4/5 bộ kiểm tra tăng, Torch Hub giảm nhẹ) [Bài 1].
- Finetune-RAG: chỉ khoảng 1,3 nghìn mẫu huấn luyện (1.653 × 80%) và một epoch đã đưa độ chính xác của phép thử "chunk đúng + chunk giả" từ 77% lên 98%; giới hạn: chunk giả do GPT-4o sinh, đáp án chấm bằng GPT-4o, chỉ 1 chunk đúng và 1 chunk giả mỗi mẫu [Bài 2].
- R-Tuning dạy từ chối theo **kiến thức nội tại** của mô hình (closed-book); khi có ngữ cảnh nhiễu, nó làm **tăng từ chối nhầm** (0,678 so với 0,355 của mô hình thường ở 0p10n) [Bài 5, 6].
- ICFT (đưa ngữ cảnh đúng và nhiễu vào lúc huấn luyện, nhãn là đáp án hoặc từ chối) giảm từ chối nhầm so với R-Tuning, nhưng làm giảm chính xác khi có ngữ cảnh đúng (OAcc 0,787 so với 0,863 của mô hình thường ở 1p9n) [Bài 6]. Hiệu quả cải thiện hơn khi kết hợp ngưỡng độ bất định lúc suy luận (Bảng 4 của bài 6).
- Câu thật có nhiều ca nên từ chối/chuyển người: 49% câu thật không gắn được tài liệu tĩnh [Bài 7].

Thiết kế rút ra cho bài toán này [Suy luận của tôi]:
1. **Định nghĩa "từ chối" theo ngữ cảnh, không theo kiến thức của mô hình**: nhãn `abstain` khi bản ghi cấp trong ngữ cảnh **không chứa** thông tin cần (cắt ngữ cảnh có chủ đích, như `sft_design.md`) hoặc khi thủ tục đúng **không có** trong các thẻ được cấp. Cách này không cần dò kiến thức mô hình như R-Tuning, và khớp nguyên tắc "đọc rồi trả lời, không học thuộc".
2. **Gây nhiễu bằng thủ tục thật gần nhất** (cùng tên khác cấp/cơ quan, cùng lĩnh vực) thay cho chunk giả của Finetune-RAG, vì lỗi truy hồi thật trong kho này chính là nhầm thủ tục họ hàng. Chưa có bài nào đo trên kho thủ tục; đây là giả thuyết cần kiểm.
3. **Tỷ lệ**: bắt đầu từ P = 70–80% mẫu có thủ tục đúng (RAFT: tối ưu thay đổi 40–100% tùy bộ dữ liệu, nên quét 60/80/100), 3–4 thẻ gây nhiễu, trong số mẫu không có thủ tục đúng thì đáp án là **từ chối kèm gợi ý hướng dẫn tra cổng**. Giữ ít mẫu từ chối (gợi ý 10–15% tổng, **[Ước lượng của tôi]**) và **đo từ chối nhầm trên mẫu có đáp án** như một chỉ số chính, vì bài 6 cho thấy từ chối huấn luyện dễ gây từ chối nhầm.
4. **Đáp án có trích nguyên văn** (bước/số liệu) trong chuỗi ngắn trước câu trả lời (RAFT), đồng thời phục vụ kiểm tự động. Đối chiếu câu trích với bản ghi để lọc.
5. **Ngưỡng lúc suy luận**: ngoài huấn luyện, đặt ngưỡng trên xác suất token chỉ bước (hoặc biên giữa hai bước) để chuyển sang hỏi lại, theo hướng bài 6 (kết hợp từ chối đã huấn luyện với từ chối theo độ bất định). Hiệu chuẩn trên tập dev vì bài 13 thấy encoder và mô hình nhỏ quá tự tin ở tác vụ mới.
6. **Không dùng RL** ở giai đoạn này: các bài RL về từ chối (TruthRL 2509.25760...) chưa đọc, và T4 không phù hợp.

### (e) Ước lượng chi phí

Mọi số trong mục này là **[Ước lượng của tôi]** từ giả định ở Mục 4, không phải số từ bài báo.

**Số mẫu cần**: không có bài nào đo cho bài toán này. Mốc tham chiếu: QLoRA báo cáo 9 nghìn mẫu chất lượng cao có thể thắng 450 nghìn mẫu loãng (bài 3); Finetune-RAG đổi hành vi với khoảng 1,3 nghìn mẫu (bài 2). Đề xuất: **đường cong dữ liệu** 1k/2k/4k/8k mẫu với Qwen3-1.7B để xem điểm bão hòa trước khi sinh nhiều. Mục tiêu ban đầu 8 nghìn mẫu sau lọc.

Phân bổ gợi ý (khoảng 8 nghìn mẫu): `current_step` 40% (chỉ thủ tục `numbered`), `field_qa` 25%, `what_is` 10%, `clarify` 10% (113 thủ tục nhiều nhánh là giới hạn; có thể thêm từ ca bước kề nhau mơ hồ), `abstain` 15%.

**Sinh và kiểm dữ liệu** (bộ sinh/kiểm không chạy trên T4; giả sử gọi API hoặc máy chủ khác): khoảng 12 nghìn mẫu thô để còn ~8 nghìn sau lọc (giả định tỷ lệ qua lọc ~65%), mỗi mẫu một lượt sinh (khoảng 1,2k token vào, 0,3k ra) và hai lượt kiểm (khoảng 1,5k vào mỗi lượt): tổng khoảng 55 triệu token, chủ yếu token vào. Kiểm tay: 300–500 mẫu để làm tập dev/test người duyệt, khoảng 2–3 phút/mẫu, tức 10–25 giờ công.

**Huấn luyện** (chi tiết ở Mục 5).

---

## 4. Giả định chung và cách ước lượng (dùng cho Mục 3(e) và Mục 5)

| Giả định | Giá trị | Ghi chú |
|---|---|---|
| Tokenization tiếng Việt | khoảng 3 ký tự/token | **Chưa đo**. Phải đo bằng tokenizer của mô hình thật trên `procedures.jsonl` |
| Độ dài dữ liệu hiện có | bản ghi đầy đủ trung vị 8.427 ký tự (p90 19.956, max 260.338); `procedures_steps.jsonl` trung vị 1.607 ký tự | Đo từ `data/raw/procedures.jsonl` (3.927 dòng) và `data/processed/procedures_steps.jsonl` |
| Một mẫu huấn luyện | khoảng 2,0 nghìn token: thẻ đúng rút gọn ~1,0k, 3 thẻ gây nhiễu ~0,25k mỗi thẻ, hỏi và đáp ~0,25k | Nếu đưa bản ghi đầy đủ + nhiều gây nhiễu sẽ dễ vượt 6–10 nghìn token, không khả thi ở T4 |
| FLOPs mỗi token khi QLoRA có gradient checkpointing | khoảng 6N (xuôi + tính lại + lan truyền ngược qua kích hoạt; không tính gradient trọng số gốc) | Suy từ cấu trúc LoRA; chưa đo |
| Thông lượng hữu dụng một T4 (fp16) | khoảng 10 TFLOPs (≈15% đỉnh) | **Giả định lớn nhất.** Khoảng dao động 5–15 TFLOPs |
| DDP 2 GPU | hiệu suất 90% | |
| Thông lượng suy ra (2×T4, token/giây) | 1.7B: ~1.760; 4B: ~750; 8B: ~375 | = 2 × 0,9 × 10e12 / (6N). Dao động ±50% |
| Bộ nhớ logit | 4.096 token × 151.669 từ vựng × 2 byte = ~1,2 GB (fp16), gấp đôi nếu fp32 | Tính loss chỉ trên vị trí đáp án (hoặc cắt khúc) để tránh tràn bộ nhớ 16 GB |
| Phiên Kaggle | 9–12 giờ; hạn mức giờ GPU hàng tuần cần kiểm tra | **[Chưa xác minh]** hạn mức tuần |
| T4 | không có bf16; dùng fp16 | Tính ổn định số học ở fp16 với từng mô hình **[Chưa xác minh]**, cần thử |

---

## 5. Ba công thức huấn luyện khả thi

### Công thức A: RAFT rút gọn, một mô hình SFT sinh có định dạng (mốc chính)

- **Mô hình**: Qwen3-4B (thử Qwen3-1.7B để dò cấu hình, Qwen3-8B hoặc Gemma-2-9B để so sánh nếu còn giờ).
- **Dạng mẫu**: system (chỉ dựa vào `<thu_tuc>`, thiếu thì nói rõ), user (1 thẻ thủ tục đúng rút gọn + 3 thẻ gây nhiễu là thủ tục thật gần nhất theo truy hồi, vị trí thẻ đúng được xáo trộn + câu hỏi), assistant (JSON: `thu_tuc`, `buoc`, `trich_dan` nguyên văn, `tra_loi`). Với mẫu từ chối: `thu_tuc: null`, trả lời nói rõ không có và hướng dẫn tra cổng.
- **Tỷ lệ**: P = 80% mẫu có thẻ đúng (quét 60/80/100), phần còn lại không có thẻ đúng; mẫu hỏi lại cho thủ tục nhiều nhánh.
- **QLoRA** (theo bài 3): NF4 + lượng tử hóa kép, LoRA **trên mọi lớp tuyến tính**, r=32–64, α=16–32, dropout 0,05–0,1, lr 1e-4 đến 2e-4 (bài 3 dùng 2e-4 cho 7B/13B), batch hiệu dụng 16, `max_grad_norm` 0,3, chỉ tính loss trên phần đáp án. Tính toán fp16 thay cho bf16 (T4).
- **Tài nguyên** [Ước lượng của tôi]: 8 nghìn mẫu × 2,0k token = 16 triệu token/epoch.

| Cấu hình | Token | Thông lượng giả định | Thời gian |
|---|---|---|---|
| 1.7B, 2 epoch | 32M | 1.760 tok/s | ~5,1 giờ (1 phiên) |
| 4B, 1 epoch | 16M | 750 tok/s | ~5,9 giờ (1 phiên) |
| 4B, 2 epoch | 32M | 750 tok/s | ~11,9 giờ (2 phiên, lưu điểm kiểm tra) |
| 8B, 1 epoch | 16M | 375 tok/s | ~11,9 giờ (sát trần phiên) |

Khoảng dao động thực tế gấp hai chiều (thông lượng ±50%): ví dụ 4B 2 epoch có thể từ ~8 đến ~24 giờ.
- **Bộ nhớ**: 4B ở 4-bit ~2,5–3 GB trọng số mỗi GPU (mỗi GPU giữ một bản trong DDP), 8B ~5,5 GB; còn dư cho kích hoạt ở dài 2–4 nghìn token với checkpointing.
- **Ưu**: đơn giản, đủ tính năng (chọn bước, hỏi lại, từ chối, diễn đạt). **Nhược**: độ chính xác chọn bước chưa có bằng chứng trực tiếp; từ chối nhầm cần theo dõi.

### Công thức B: Hai tầng, encoder chọn bước/thủ tục + bộ sinh nhỏ diễn đạt

- **Encoder**: cross-encoder đa ngôn ngữ, chấm từng lựa chọn (mỗi bước là một lựa chọn; hoặc mỗi thẻ thủ tục) từ điểm kiểm tra reranker, huấn luyện bằng entropy chéo trên softmax các lựa chọn (như bài 13; bài đó chỉ chạy tiếng Anh). Chọn điểm kiểm tra cụ thể: **[Chưa xác minh]** (xem 3(b)).
- **Dữ liệu**: cùng nguồn câu người dân tổng hợp ở Mục 3(c), nhãn bước từ bộ tách; hard negative là bước kề nhau và bước trong thủ tục họ hàng. Biên giữa hai bước cao nhất thấp thì chuyển sang hỏi lại.
- **Bộ sinh**: Qwen3-1.7B hoặc 4B tinh chỉnh ngắn (Công thức A bản nhẹ) chỉ nhận **bước đã chọn** và viết trả lời.
- **Tài nguyên** [Ước lượng của tôi, giả định encoder cỡ ~0,57B tham số]: bước: 6 nghìn lời × ~5 lựa chọn = 30 nghìn cặp × ~384 token = 11,5 triệu token/epoch; 3 epoch = 35 triệu token. Thông lượng 2×T4 khoảng 2×0,9×10e12/(6×0,57e9) ≈ 5,3 nghìn token/giây → khoảng 1,8 giờ. Xếp hạng thủ tục (nếu cùng làm): 20 nghìn câu × 8 cặp × 256 token = 41 triệu token/epoch, 2 epoch ≈ 4,3 giờ.
- **Ưu**: rẻ, nhanh khi suy luận, thứ tự lựa chọn không ảnh hưởng (bài 13: chấm từng lựa chọn không đổi đáp án khi đảo). **Nhược**: hai mô hình, lỗi lan truyền, cần tự xử lý hỏi lại/từ chối bằng ngưỡng; bằng chứng chỉ tiếng Anh.

### Công thức C: Công thức A cộng giai đoạn từ chối/hỏi lại theo ngữ cảnh (ICFT) và ngưỡng suy luận

- Giai đoạn 1: như A (không có hoặc ít mẫu từ chối).
- Giai đoạn 2: tinh chỉnh ngắn (LoRA tiếp tục, lr thấp hơn 2–3 lần) trên bộ trộn: mẫu có thẻ đúng (đáp án), mẫu chỉ có thẻ nhiễu (từ chối/hỏi lại), mẫu thủ tục nhiều nhánh (hỏi lại). Nhãn quyết định **theo nội dung ngữ cảnh**, không dò kiến thức mô hình (khác R-Tuning).
- Suy luận: ngưỡng trên xác suất token bước/biên giữa hai bước, hiệu chỉnh trên dev để cân bằng từ chối đúng và từ chối nhầm.
- **Tài nguyên** [Ước lượng của tôi]: thêm ~2–3 nghìn mẫu × 2k token = 4–6 triệu token; với 4B khoảng 1,5–2,2 giờ.
- **Lý do**: bài 6 cho thấy R-Tuning gây từ chối nhầm trong RAG, còn ICFT nhẹ hơn và ngưỡng suy luận cải thiện thêm.

---

## 6. Khuyến nghị lộ trình

1. **Tuần đầu** (không cần GPU): đo tokenizer thật trên dữ liệu; gom nhóm trùng nội dung để tách train/dev/test; dựng **tập dev/test người duyệt** 300–500 mẫu và **bộ thử câu người thật** 50–150 câu; chọn 2–3 mô hình ứng viên.
2. **Mốc rẻ** (1–2 giờ GPU): encoder chấm từng lựa chọn cho bước (Công thức B) và Qwen3-1.7B + Công thức A. So sánh trên dev ở ba chỉ số: độ chính xác bước, hỏi lại đúng, từ chối đúng và từ chối nhầm.
3. **Đường cong dữ liệu** với 1.7B: 1k/2k/4k/8k mẫu, quét P ∈ {60, 80, 100} và số thẻ nhiễu ∈ {2, 4}. Đây là các tham số mà bài 1 cho thấy phụ thuộc bộ dữ liệu.
4. **Mô hình chính**: Qwen3-4B (và một đối chứng 8B hoặc Gemma-2-9B nếu còn giờ) với công thức tốt nhất, rồi Công thức C.
5. **Báo cáo kết quả theo hai bộ**: bộ sinh (kiểm độ phủ) và bộ câu thật (kiểm độ bền), kèm khoảng tin cậy qua nhiều hạt ngẫu nhiên nếu đủ giờ. Không cộng gộp hai bộ làm một điểm, theo ý bài 7.

---

## 7. Rủi ro và giới hạn của bằng chứng

| Rủi ro | Mức | Ghi chú |
|---|---|---|
| Không có bài đo trực tiếp trên "chọn thủ tục/bước tiếng Việt" | Cao | Mọi so sánh mô hình lấy từ bài khác (pháp luật, NLU, toán); phải đo lại trên dữ liệu của mình |
| Số liệu thông lượng T4 là giả định | Cao | Đo ở 50 bước đầu; sai số ±50% có thể đẩy 4B/2 epoch qua 2 phiên |
| fp16 trên T4 (không bf16), không biết độ ổn định của từng mô hình | Trung bình | Thử ngắn trước; chuẩn bị phương án đổi mô hình hoặc giảm lr |
| Câu tổng hợp dễ hơn câu thật, làm điểm dev phồng | Cao | Bài 7 (bối cảnh chatbot đại học, không phải tiếng Việt) cho mức giảm Hit@5 rất lớn; dùng bộ thử câu thật |
| Từ chối nhầm sau huấn luyện từ chối | Trung bình | Bài 6; đo OR như chỉ số chính |
| Rò rỉ qua thủ tục trùng nội dung | Trung bình | Gom nhóm trùng; loại thủ tục có trong eval |
| Nhãn bước sai ở thủ tục không có "Bước N" | Trung bình | Chỉ dùng `numbered` ở vòng đầu |
| Bài 2026 chưa qua thời gian kiểm chứng; bài 13 chỉ tiếng Anh | Trung bình | Dùng làm gợi ý thiết kế, không làm cơ sở khẳng định |
| Giấy phép mô hình và điều khoản dịch vụ khi dùng API đóng để sinh dữ liệu | Trung bình | Qwen3 Apache 2.0 và SEA-LION MIT đã đọc; các mô hình khác và điều khoản API **[Chưa xác minh]** |
| RAFT giả định kiểm thử trên cùng tập tài liệu đã huấn luyện (trong miền) | Trung bình | Thiết kế của ta tách theo thủ tục (kiểm khả năng đọc thủ tục chưa thấy) nghiêm ngặt hơn RAFT; nên báo cả hai: thủ tục chưa thấy (đọc hiểu) và thủ tục đã thấy với câu hỏi mới (nếu sản phẩm chạy trên cùng kho) |

## 8. Nguồn dữ liệu nội bộ đã dùng

- `docs/sft_design.md` (thiết kế các loại mẫu, kiểm chứng, hạn chế).
- Thống kê độ dài đo trực tiếp từ `data/raw/procedures.jsonl` (3.927 dòng; độ dài bản ghi đầy đủ trung vị 8.427 ký tự) và `data/processed/procedures_steps.jsonl` (trung vị 1.607 ký tự).
