# 01. Chọn đúng thủ tục (truy hồi + xếp hạng lại + từ chối)

Trạng thái: bản nghiên cứu 2026-12-04. Phạm vi: chỉ mảng (1) "chọn đúng thủ tục trong kho ~3,9k thủ tục". Mảng (2) chọn bước không nằm ở đây.

Quy ước độ tin cậy dùng trong file:
- **[đã đọc]**: số liệu lấy từ nội dung bài mà công cụ alphaXiv trả về (đã hỏi/đọc PDF).
- **[đo trên dữ liệu dự án]**: tôi tự chạy trên `procedures.jsonl` và `eval_preview_100.jsonl` (script tạm, không lưu vào repo).
- **[ước tính]** / **[chưa xác minh]**: suy luận của tôi hoặc điều không kiểm được bằng công cụ. Không coi là kết quả.

---

## 1. Bức tranh dữ liệu của dự án (đo được)

| Mục | Giá trị |
|---|---|
| Kho thủ tục | 3.927 bản ghi, 235 `category_name`, nội dung trung vị 3.719 ký tự, tên thủ tục trung vị 18 từ |
| Cờ cấp thực hiện | có `is_ministry`, `is_province`, `is_ward`... (tổ hợp phổ biến: chỉ tỉnh 1.665; chỉ bộ 1.343; chỉ xã 375) |
| Trùng tên | 9 tên trùng nguyên văn (23 thủ tục). Gộp tên sau khi bỏ từ chỉ cấp (cách làm thô của tôi): 76 nhóm, 162 thủ tục (~4% kho) |
| Eval xem trước | 100 câu, mỗi câu đúng 1 mã gold. Loại: factual_lookup 30, paraphrase 30, scenario 30, aspect_hoso 6, aspect_phi_dk 2, keyword_short 2 |
| Độ dài câu hỏi (số từ TB) | keyword_short 6,5; paraphrase 18,3; aspect 19-19,5; factual 22,7; scenario 36,8 |
| Không có trong kho | 19/100 (paraphrase 6, scenario 5, aspect_hoso 3, factual 3, aspect_phi_dk 1, keyword_short 1) |
| Gold có "anh em cùng tên" trong kho | chỉ 2/81 câu trong kho, theo cách gộp tên thô ở trên |

**Mốc BM25 tự đo** [đo trên dữ liệu dự án] (BM25 tự cài, unigram + bigram, không tách từ tiếng Việt, 81 câu có gold trong kho):

| Tài liệu được lập chỉ mục | R@1 | R@5 | R@20 | R@50 |
|---|---|---|---|---|
| Chỉ tên thủ tục | 0,72 | 0,85 | 0,94 | 0,96 |
| Tên + lĩnh vực + 1.500 ký tự nội dung | 0,51 | 0,83 | 0,93 | 0,95 |

Theo loại câu (chỉ tên): factual R@1 0,67 / R@20 0,85 (n=27); paraphrase 0,79 / 1,00 (n=24); scenario 0,68 / 0,96 (n=25).

Ba điều rút ra, kèm giới hạn:
1. **Khoảng trống nằm ở độ chính xác hạng 1, không ở độ phủ.** R@20 đã ~0,94 chỉ bằng từ khoá, còn R@1 là 0,72. Việc đáng làm nhất là xếp hạng lại và tách ứng viên gần giống nhau.
2. **Biểu diễn ngắn tốt hơn biểu diễn dài** (R@1 0,72 so với 0,51). Nên lập chỉ mục bản ghi rút gọn (tên, lĩnh vực, cấp, đối tượng, cơ quan), không nhét cả nội dung.
3. **Cẩn thận khi tin con số này.** Câu eval nhiều khả năng do LLM sinh từ chính thủ tục, nên chứa từ trong tên (rò rỉ từ vựng); mỗi nhóm chỉ 24-27 câu (khoảng tin cậy rộng, chưa tính); `keyword_short` chỉ có 2 câu nên không kết luận được gì. Câu hỏi thật của người dân gần như chắc chắn khó hơn.

Giả thuyết "nhiều thủ tục giống tên, khác cấp thực hiện" **chưa được dữ liệu xem trước ủng hộ mạnh** (2/81). Nên kiểm lại bằng cách đo trên toàn kho (số cặp thủ tục có độ tương đồng tên rất cao) trước khi dồn công vào đào âm khó theo cấp.

---

## 2. Bài báo đã đọc

Tất cả ID dưới đây do công cụ alphaXiv trả về và tôi đã đọc nội dung (hỏi PDF), không chỉ đọc tiêu đề. Số liệu lấy từ bảng/đoạn trong bài. Lưu ý chung: nhiều bài 2026 là bản preprint, ít phiếu, chưa qua bình duyệt; xem cột "Cảnh báo".

### 2.1 Truy hồi đa ngữ, tiếng Việt, văn bản pháp luật

| arXiv ID | Năm | Đóng góp (1 dòng) | Số liệu chính | Liên quan / cảnh báo |
|---|---|---|---|---|
| 2402.03216 | 2024 | M3-Embedding (BGE-M3): một mô hình cho dense + sparse + multi-vector, 100+ ngôn ngữ, tới 8.192 token; tự chưng cất giữa 3 kiểu điểm | MIRACL nDCG@10 TB: Dense 69,2; Sparse 53,9; Multi-vec 70,5; Dense+Sparse 70,4; All 71,5 (BM25 31,9, mE5-large 66,6). MKQA (xuyên ngôn ngữ) Recall@100 tiếng Việt: Dense 76,6; All 76,9; BM25 46,6. Trên tài liệu dài (MLDR), Sparse 62,2 vượt Dense 52,5. Trọng số hybrid dùng trong bài: dense 1, sparse 0,3, multi-vec 1 | Ứng viên chính cho tầng truy hồi. Tiếng Việt không có trong MIRACL; chỉ có số MKQA. Sparse mạnh khi văn bản dài: hợp với câu tình huống dài |
| 2507.21500 | 2025 | VN-MTEB: 41 bộ dữ liệu, 6 tác vụ cho embedding tiếng Việt (dịch từ MTEB bằng LLM + lọc) | Điểm truy hồi TB (15 bộ): gte-Qwen2-7B-instruct 46,05; m-e5-large-instruct 40,88; bge-m3 39,84; Vietnamese-Embedding 34,18; vietnamese-bi-encoder 25,37 | BGE-M3 ngang hoặc hơn các mô hình tiếng Việt chuyên biệt về truy hồi. Cảnh báo: dữ liệu là bản dịch (giữ lại ~66% mẫu truy hồi), không phải câu hỏi hành chính thật |
| 2412.00657 | 2024 | Sinh 507k truy vấn pháp luật tiếng Việt bằng Llama 3 70B (nhắc theo "khía cạnh"), lọc bằng BGE-M3, rồi huấn luyện bi-encoder/ColBERT với âm khó đào bằng BGE-M3 | TVPL (test 10k): MRR@10 BM25 21,60; BGE-M3 32,68; bi-encoder tinh chỉnh 70,37; ColBERT 73,90. Chi phí sinh dữ liệu ~200 USD. Ngoài miền (Zalo QA 2019): BGE-M3 zero-shot 76,69 vượt bi-encoder tinh chỉnh 69,57. Nhắc theo khía cạnh: passage hit@10 82,06% so với 8,26% khi nhắc thường | Bằng chứng gần nhất cho hướng "sinh truy vấn tổng hợp + âm khó + tinh chỉnh" ở tiếng Việt pháp luật. Tinh chỉnh hẹp có thể mất khả năng tổng quát hoá. Huấn luyện bằng TPU, không phải T4 |
| 2509.09131 | 2025 | ViRanker: cross-encoder tiếng Việt trên nền BGE-M3, huấn luyện bằng âm khó lai (BM25 + dense + MMR) | MMARCO-VI: NDCG@3 0,6815 (bge-reranker-v2-m3 0,6087; PhoRanker 0,6625). Suy luận trên T4: 37,9 ms/truy vấn (batch 8), 12,3 GB đỉnh bộ nhớ | Ứng viên reranker tiếng Việt chạy được trên T4. Cảnh báo: chỉ 1 benchmark, tự báo cáo; bài tự nêu yếu ở truy vấn ngắn kiểu tra cứu |
| 2609.39189 | 2026 | ViLegalExpert: 177k câu hỏi tư vấn pháp luật thật, bằng chứng do chuyên gia xác nhận | Truy hồi: BM25 MRR 23,23; "dense" 17,51; hybrid 26,16 (F1 18,06, P 12,24) | Hybrid thắng từng nhánh riêng; từ vựng pháp lý chuẩn hoá giúp BM25. Mức tuyệt đối thấp. Baseline dense trong bài yếu (không phải BGE-M3), nên đừng suy ra "dense kém" |

### 2.2 Đào âm khó và huấn luyện reranker

| arXiv ID | Năm | Đóng góp | Số liệu chính | Liên quan / cảnh báo |
|---|---|---|---|---|
| 2407.15831 | 2024 | NV-Retriever: đào âm khó "có nhận biết dương": bỏ ứng viên có điểm cao hơn ngưỡng so với điểm của dương (TopK-PercPos 95%, TopK-MarginPos 0,05) để loại âm giả | e5-large, NDCG@10 TB: Naive Top-K 54,07 → TopK-PercPos 58,56. Quy mô lớn (Mistral-7B): 51,44 → 60,55. Tỉ lệ âm giả do LLM chấm: 38,8% (NQ), 47% (StackExchange) với Naive Top-K; giảm 57% và 50% khi dùng phương pháp của bài. Teacher có thể là embedding hoặc reranker | Quy tắc đào âm nên dùng. Mô hình lớn nhất huấn luyện 90 giờ trên 8×A100: chỉ lấy ý tưởng, không lấy quy mô |
| 2610.24478 | 2026 | Huấn luyện reranker pháp luật Trung Quốc bằng âm khó theo giai đoạn (đào bằng embedding, rồi tự đào bằng chính reranker); LoRA r=16 | Recall@300 của Qwen3-Embedding-4B: 95,34% (STARD), 95,07% (CSAID). Reranker 4B: STARD MRR 0,6783 → 0,7126; CSAID MRR 0,8369 → 0,9094. Giai đoạn "động" không tốt hơn đồng đều. Với 0,6B, STARD giảm (0,5778 → 0,5310 sau Stage2) | Khớp kết luận mục 1: khi độ phủ đủ cao thì tối ưu reranker. Cảnh báo: bản 0,6B có thể làm tệ đi trên một bộ; cần giữ bộ dev tách riêng |
| 2505.18366 | 2025 | Đào âm khó cho reranker miền doanh nghiệp (ghép nhiều embedding + PCA; chọn âm gần truy vấn hơn dương nhưng xa dương) | Reranker nội bộ: MRR@3 0,42 → 0,57; MRR@10 0,45 → 0,64. Học với 1.000 cặp: 0,57/0,64; với 100 cặp: 0,46/0,49 | Cho thấy cỡ dữ liệu nhỏ (vài trăm tới ~1.000 truy vấn) đã có lợi. Cảnh báo: tiêu chí chọn âm của bài (âm gần truy vấn hơn dương) ngược với NV-Retriever và dễ sinh âm giả; không dùng nguyên văn |
| 2610.35045 | 2026 | CA-HNM: chọn âm khó bằng luật không tương thích dựa trên cấu trúc miền (sai cấp độ, sai phạm vi, sai đích) | So với âm cùng hạng nhưng không dùng luật: NDCG@10 cao hơn ở 6/8 cấu hình, 4 khoảng tin cậy nằm hẳn trên 0 (chủ yếu loss triplet). Nhưng giá trị tuyệt đối thường thấp hơn âm ngẫu nhiên (ví dụ MOOCCubeX: DPR-Random 0,3280 so với CA-HNM-Pure 0,1724, BGE + cached MNRL) | Ý tưởng "dùng thuộc tính có cấu trúc (cấp thực hiện, đối tượng) để tạo âm" rất sát bài toán của ta, nhưng bằng chứng hỗn hợp, thực nghiệm trên dữ liệu giáo dục. Dùng như một nguồn âm trong hỗn hợp, không dùng riêng |
| 2209.11755 | 2022 | Promptagator: LLM nhắc ít mẫu (≤8) sinh truy vấn tổng hợp theo đúng ý định tìm kiếm của tác vụ; lọc nhất quán vòng tròn (truy vấn phải lấy lại đúng tài liệu nguồn) | BEIR 11 bộ, nDCG@10 TB: bi-encoder 110M few-shot 47,8; ColBERT v2 46,2; thêm reranker 110M: 52,8. Lọc nhất quán: +2,5 điểm TB | Công thức sinh dữ liệu cho kho nhỏ, ít nhãn. Dùng LLM 137B, ta sẽ dùng LLM nhỏ hơn: chất lượng chưa biết [chưa xác minh] |

### 2.3 Xếp hạng lại bằng LLM, truy hồi sinh

| arXiv ID | Năm | Đóng góp | Số liệu chính | Liên quan / cảnh báo |
|---|---|---|---|---|
| 2312.02724 | 2023 | RankZephyr: LLM 7B mã nguồn mở xếp hạng danh sách (listwise) kiểu cửa sổ trượt, chưng cất từ RankGPT-3.5 rồi RankGPT-4 | DL19/DL20 nDCG@10 (top-100 từ SPLADE++): 0,7816/0,8159 (RankGPT-4: 0,7464/0,7076). Chỉ xếp lại top-20: 0,7780/0,7900. Chịu được đảo thứ tự đầu vào. Học giai đoạn 1: ~40 giờ trên 8×RTX A6000; giai đoạn 2 chỉ 5K truy vấn GPT-4 | Dạng "chọn 1 trong ~20 thủ tục" đúng kiểu listwise, nhưng mô hình huấn luyện cho tiếng Anh (MS MARCO). Chi phí huấn luyện lớn hơn mức có sẵn. Chưa có bằng chứng tiếng Việt [chưa xác minh] |
| 2509.22116 | 2025 | So sánh lý thuyết + thực nghiệm truy hồi sinh (GR, sinh mã tài liệu) với truy hồi dày (DR) | Khi kho phình ra, DR giảm nhanh hơn GR (NQ: Hit@1 −6,9 so với −3,3). Nhưng bài nói rõ GR không vượt DR ổn định: phụ thuộc cách đặt docid, lỗi lan truyền khi giải mã, và cập nhật kho thường phải huấn luyện lại. Gợi ý (chưa thử) ghép GR cho tiền tố thô + DR cho phần mịn | Kho 3,9k là nhỏ (ưu thế của GR là khi kho lớn); thủ tục thay đổi liên tục (nhược điểm của GR). Không khuyến nghị làm đường chính |

### 2.4 Xử lý "không có thủ tục khớp" (từ chối trả lời)

| arXiv ID | Năm | Đóng góp | Số liệu chính | Liên quan / cảnh báo |
|---|---|---|---|---|
| 2609.15578 | 2026 | "Magnitude Mirage": ngưỡng trên điểm cao nhất (s1) là tín hiệu từ chối kém; chênh lệch điểm (s1 − sk) tốt hơn, không tốn thêm suy luận | AUROC@25 BEIR, ví dụ Instructor-Large: MaxScore 0,583 → Score Gap 0,741. Chọn lọc đầu-cuối: độ chính xác 65,8% (MaxScore) so với 74,1% (Gap@25) khi chỉ trả lời 10% câu tự tin nhất; nền 63,5%. Chặn trên vẫn khiêm tốn (AUROC 0,55-0,65 trên BRIGHT) | Dùng chênh điểm top-1 và top-k làm đặc trưng từ chối. Ngưỡng cần hiệu chỉnh trên tập giữ lại. Chưa thử trên tiếng Việt hay kho thủ tục |
| 2611.25754 | 2026 | ADAPT: định tuyến bằng truy hồi + dịch vụ dự phòng; tín hiệu = (điểm cao nhất − trung vị); ngưỡng phụ thuộc cỡ tập ứng viên K: T(K)=c0+c1·lnK, hiệu chỉnh chỉ cần truy vấn ngoài miền | Ở K=14, ngưỡng cố định để lọt 34-68% truy vấn ngoài miền; ngưỡng theo K tăng "general recall" 28-40 điểm, mất 1-5 điểm "specialist recall". Qwen3-Reranker-4B độ chính xác 81,35% (K=14) so với LLM qwen3:32b 86,88% | Hiệu chỉnh từ chối chỉ bằng truy vấn ngoài miền là điều ta làm được. Cảnh báo: K chỉ tới 14 (MMLU), tiếng Anh; kho của ta K≈3.900, hoàn toàn nằm ngoài vùng đã kiểm. Tác giả tự nêu: K lớn thì phân bố chồng lấn, cần định tuyến phân cấp |
| 2610.22652 | 2026 | RAG song ngữ ngân hàng: BGE-M3 dense + BM25 hợp nhất RRF (k=60), bge-reranker-v2-m3 xếp lại 20→5, cổng 3 kết quả (Trả lời / Liên quan nhưng sai họ / Không có) | 210 truy vấn: Top-1 50,48% → 79,05%, MRR@5 0,571 → 0,797 (đổi nhiều thành phần cùng lúc). 26 ca đầu-cuối: 4/4 ca từ chối đúng; thành công "nghiêm ngặt" 69,2% (18/26) | Kiến trúc tham chiếu sát bài toán (người dùng tả nhu cầu, trang dịch vụ dùng từ khác). Bằng chứng yếu: truy vấn là diễn đạt lại của 22 câu gốc, tập nhỏ, tự đánh giá |

### 2.5 Câu hỏi dài/mơ hồ (viết lại truy vấn)

| arXiv ID | Năm | Đóng góp | Số liệu chính | Liên quan / cảnh báo |
|---|---|---|---|---|
| 2605.29271 | 2026 | CoHyDE: huấn luyện chung bộ viết lại (LLM 4B) và bộ mã hoá, sinh "mô tả giống danh mục" thay vì diễn đạt lại truy vấn | ToolBench 10k công cụ, NDCG@5: viết lại truy vấn kiểu paraphrase trên câu mơ hồ G3 chỉ 6,2 (thấp hơn BGE gốc 8,3), còn HyDE sinh mô tả 17,4. Ghép HyDE zero-shot với encoder đã tinh chỉnh làm tệ đi (G1: 84,2 → 73,4). CoHyDE (3 vòng): +2,5 (câu chuẩn), +6,3 (câu mơ hồ) so với encoder tinh chỉnh | Mẫu hình giống ta: câu đời thường so với "tên thủ tục" hành chính. Bài học: đừng gắn HyDE zero-shot lên encoder đã tinh chỉnh; thử HyDE trên nền chưa tinh chỉnh hoặc huấn luyện encoder trên truy vấn đa phong cách. Tiếng Anh, danh mục API; chưa chắc chuyển sang tiếng Việt |

### 2.6 Đã thấy trong kết quả tìm kiếm nhưng CHƯA đọc (không dùng làm bằng chứng)

2202.06991 (DSI gốc), 2309.15088 (RankVicuna), 2604.05764 (truy hồi sinh và mơ hồ định danh), 2503.07470 (truy hồi tiếng Việt), 2611.09200 (truy hồi điều luật tiếng Việt). Chỉ biết tiêu đề/tóm tắt: [chưa xác minh] nội dung.

---

## 3. Các phương án khả thi trên Kaggle 2×T4

Giả định phần cứng: 2 GPU T4 16 GB, không có bf16 (dùng fp16), phiên có giới hạn thời gian [kiến thức chung, chưa kiểm bằng công cụ trong phiên này]. Mọi ước lượng giờ chạy/VRAM dưới đây là [ước tính] của tôi, chưa chạy thử.

Thiết kế chung cho cả 3 phương án:
- **Biểu diễn thủ tục**: bản rút gọn ~150-250 token (tên, lĩnh vực, cấp thực hiện, đối tượng, cơ quan, 1-2 câu kết quả). Dẫn chứng: mục 1 (ngắn thắng dài ở BM25, tự đo) và 2505.18366 (reranker cải thiện nhiều hơn trên tài liệu ngắn: MRR@3 0,481 → 0,61, so với tài liệu dài 0,423 → 0,475).
- **Tách từ tiếng Việt cho nhánh từ vựng** (BM25/sparse): mốc BM25 của tôi chưa tách từ nên còn dư địa [chưa đo].
- **Quy tắc dữ liệu**: chia theo thủ tục; loại mọi thủ tục có trong eval (đúng nguyên tắc 3 của `sft_design.md`); không dùng 100 câu xem trước làm ví dụ few-shot.

### Phương án A. Hybrid không huấn luyện + reranker có sẵn + từ chối bằng chênh điểm

- Truy hồi: BM25 (đã tách từ) + BGE-M3 dense + sparse (trọng số khởi điểm theo bài M3: 1 / 0,3), hợp nhất bằng RRF hoặc cộng điểm; lấy top-30.
- Xếp hạng lại: `bge-reranker-v2-m3` hoặc ViRanker (đều xuất hiện trong bài đã đọc), điểm cuối = reranker.
- Từ chối: đặc trưng = chênh lệch điểm top-1 và top-k (theo 2609.15578, 2611.25754), ngưỡng chọn trên tập giữ lại.
- Chi phí [ước tính]: 0,5-1 ngày công; GPU chỉ để mã hoá 3,9k bản ghi và xếp hạng lại (vài phút tới vài chục phút trên T4). Không cần dữ liệu huấn luyện.
- Rủi ro: không học được ngữ cảnh "thủ tục công" (từ viết tắt, cách người dân tả). Hạng 1 giữa thủ tục gần nghĩa vẫn có thể sai. Ngưỡng từ chối phải hiệu chỉnh với kho lớn, ngoài vùng bài ADAPT đã kiểm.
- Kỳ vọng (giả thuyết, chưa đo): vượt BM25 ở R@1 trên câu paraphrase/scenario; là mốc so sánh bắt buộc cho các phương án sau.

### Phương án B. Phương án A + sinh truy vấn tổng hợp + tinh chỉnh reranker (và tuỳ chọn encoder) bằng âm khó có lọc

1. Sinh dữ liệu: với mỗi thủ tục (trừ tập giữ lại), LLM sinh ~8-12 truy vấn đủ 6 kiểu như eval (tra cứu, diễn đạt lại, tình huống dài, từ khoá ngắn, hỏi hồ sơ, hỏi phí/điều kiện). Dùng nhắc theo "khía cạnh" (2412.00657: 82,06% so với 8,26% passage hit@10) và lọc nhất quán vòng tròn: truy vấn phải lấy lại đúng thủ tục nguồn trong top-k của hybrid (Promptagator; 2412.00657 dùng top-40, Promptagator dùng top-1). Quy mô ~35-45k cặp. Chi phí LLM: bài 2412.00657 tốn ~200 USD cho 507k truy vấn bằng Llama 3 70B → nội suy tuyến tính ~16 USD cho 40k [ước tính thô, giá và mô hình khác thì khác]. Có thể chạy LLM nhỏ cục bộ nhưng chất lượng tiếng Việt chưa kiểm.
2. Đào âm: top-50 từ hybrid, bỏ dương, **lọc âm giả theo NV-Retriever** (loại ứng viên có điểm teacher > 95% điểm của dương; teacher có thể là reranker). Thêm 1-2 âm "anh em" (cùng nhóm tên/lĩnh vực, khác cấp hoặc đối tượng; tinh thần CA-HNM), nhưng xem điều kiện ở mục 4.
3. Huấn luyện: (i) cross-encoder `bge-reranker-v2-m3` hoặc ViRanker bằng LoRA (cách làm của 2610.24478: LoRA r=16, hai giai đoạn: âm từ embedding rồi âm tự đào); (ii) tuỳ chọn tinh chỉnh BGE-M3 bằng loss kiểu cached multiple-negatives (như CA-HNM dùng, cho phép batch lớn trên GPU nhỏ). VRAM của mô hình ~568M tham số [ước tính]: LoRA vừa T4; tinh chỉnh toàn bộ cần checkpointing và độ dài ≤256-512 token, có thể chật.
4. Từ chối: huấn luyện bộ phân loại nhỏ (hoặc ngưỡng) trên đặc trưng điểm (chênh top-1/top-k, độ rộng phân bố) với tập "không khớp" mô phỏng: giấu 10-15% thủ tục khỏi chỉ mục rồi dùng truy vấn của chúng làm câu "không có".
- Chi phí [ước tính]: 3-6 ngày công, GPU vài giờ tới vài chục giờ tuỳ có tinh chỉnh encoder không; phần tốn nhất là sinh và kiểm dữ liệu.
- Rủi ro: (a) truy vấn tổng hợp lệch phân bố câu người thật (2412.00657: mô hình tinh chỉnh hẹp thua BGE-M3 zero-shot ngoài miền); (b) âm giả và nhãn mơ hồ giữa thủ tục anh em; (c) 2610.24478: tinh chỉnh có thể hạ một bộ đo (0,6B trên STARD) nên luôn giữ bản A làm đối chứng; (d) kết quả đo trên 81 câu có khoảng tin cậy rộng.
- Kỳ vọng: cải thiện R@1/MRR so với A là có cơ sở (2610.24478, 2505.18366, 2412.00657 đều thấy), nhưng độ lớn trên miền thủ tục [chưa biết].

### Phương án C. Xếp hạng lại bằng LLM listwise (hoặc truy hồi sinh) làm tầng cuối

- Biến thể C1: LLM 7B-8B (4-bit) nhận top-10 đến 20 bản ghi rút gọn và câu hỏi, trả về thứ tự/ID (kiểu RankZephyr). Dùng mô hình đa ngữ có sẵn zero-shot hoặc tinh chỉnh bằng chưng cất từ LLM lớn. RankZephyr gốc huấn luyện 40 giờ trên 8×A6000 với 100k truy vấn tiếng Anh, vượt khả năng của ta nếu làm lại; chỉ khả thi bản chưng cất nhỏ (vài nghìn truy vấn, ý tưởng giai đoạn 2 dùng 5K truy vấn).
- Biến thể C2: truy hồi sinh (DSI/GR) mã thủ tục. Kho 3,9k nhỏ nên GR khả thi về mặt huấn luyện, nhưng 2509.22116 nói GR không vượt DR ổn định, lỗi lan truyền khi giải mã, và kho đổi thì phải huấn luyện lại.
- Chi phí [ước tính]: C1 suy luận vài giây/truy vấn trên T4 4-bit; huấn luyện chưng cất cần 1-2 tuần công kể cả tạo nhãn; C2 cần huấn luyện lại mỗi lần cập nhật kho.
- Rủi ro: chậm, khó tái lập, chưa có bằng chứng tiếng Việt và miền thủ tục; LLM nhỏ có thể bịa ID ngoài danh sách (cần ràng buộc đầu ra).
- Kỳ vọng: trần có thể cao ở các ca tình huống phức tạp, nhưng chi phí/rủi ro lớn nhất trong ba phương án.

### So sánh

| Tiêu chí | A: hybrid + reranker sẵn | B: A + dữ liệu tổng hợp + tinh chỉnh | C: LLM listwise / GR |
|---|---|---|---|
| Công sức | Thấp (≈0,5-1 ngày) | Trung bình (≈3-6 ngày) | Cao (≈1-2 tuần) |
| GPU Kaggle 2×T4 | Dư sức | Vừa (LoRA, cached loss) | Chật (huấn luyện); suy luận chậm |
| Tiền LLM sinh dữ liệu | Không | Có (≈ chục USD nếu dùng API) [ước tính] | Có (chưng cất) |
| Bằng chứng trong bài đã đọc | Mạnh (2402.03216, 2610.22652, 2609.39189) | Khá (2610.24478, 2412.00657, 2407.15831, 2209.11755) | Yếu cho tiếng Việt/miền này |
| Rủi ro chính | Trần thấp ở hạng 1 | Phân bố tổng hợp lệch; âm giả | Chi phí, độ ổn định, cập nhật kho |
| Giá trị cho đề tài | Mốc bắt buộc | Đóng góp chính | Hướng mở rộng |

---

## 4. Khuyến nghị

**Làm A trước, rồi B có chọn lọc; C chỉ là thí nghiệm phụ nếu còn thời gian. Từ chối làm theo lớp tín hiệu điểm, đo riêng.**

Lý do:
1. Mục 1 cho thấy độ phủ đã gần 0,94 (R@20) chỉ bằng từ khoá. Phần cần cải thiện là hạng 1, nơi reranker và âm khó có tác dụng (2610.24478 cũng lập luận tối ưu reranker khi độ phủ đã cao).
2. Hybrid được ủng hộ lặp lại: M3 (Dense+Sparse hơn từng nhánh), ViLegalExpert (hybrid 26,16 so với BM25 23,23 và dense 17,51), kiến trúc ngân hàng (RRF). Rẻ, chạy được trên T4.
3. B có bằng chứng thực nghiệm khá, ngân sách dữ liệu vừa phải (2505.18366: vài trăm đến ~1.000 truy vấn đã có lợi).
4. C tốn kém và thiếu bằng chứng tiếng Việt; GR đi ngược yêu cầu cập nhật thủ tục thường xuyên.

Thứ tự thực hiện đề xuất:
1. **Dựng hệ đo trước** (nửa ngày): tách `in-corpus` (81) và `out-of-corpus` (19) và báo cáo riêng; R@1/5/20, MRR; khoảng tin cậy bootstrap; theo từng `q_type`. Kiểm lại 19 câu "ngoài kho" bằng so khớp mờ theo tên một lần nữa; nếu thật sự không có, đây chính là bộ thử nghiệm từ chối (19 là quá ít, cần tạo thêm bằng cách giấu thủ tục).
2. **A**, đo BM25 có tách từ, BGE-M3 (dense/sparse/hybrid), +reranker. Xác nhận bằng số trước khi tốn công huấn luyện.
3. **B1: sinh dữ liệu** có lọc nhất quán, có thủ tục giữ lại để mô phỏng "không có".
4. **B2: tinh chỉnh reranker bằng LoRA** với âm lọc NV-Retriever (TopK-PercPos 95%), so với A trên cùng bộ dev. Chỉ tinh chỉnh encoder nếu recall@20 của A thực sự thấp ở dữ liệu thật.
5. **Từ chối**: chênh điểm top-1/top-k + hiệu chỉnh trên truy vấn ngoài kho mô phỏng; đo AUROC và độ chính xác chọn lọc theo độ phủ.
6. **Hạng 1 mơ hồ giữa thủ tục anh em**: thay vì ép chọn, trả về top-2/3 hoặc kích hoạt kiểu mẫu `clarify` của `sft_design.md` (hỏi lại cấp/đối tượng).

Xử lý theo loại câu (đề xuất thiết kế, không phải kết luận từ bài):
- **Tình huống dài (≈37 từ)**: nhánh sparse/BM25 vẫn hiệu quả ở văn bản dài (M3: Sparse > Dense trên MLDR). Sinh truy vấn tình huống trong dữ liệu huấn luyện. Thử rút gọn tình huống thành "ý định chính" bằng LLM, nhưng theo CoHyDE, paraphrase truy vấn không giúp bằng sinh mô tả kiểu danh mục; và đừng ghép HyDE zero-shot lên encoder đã tinh chỉnh.
- **Từ khoá ngắn (≈6,5 từ)**: chỉ 2 câu trong eval xem trước, không đủ để chọn kỹ thuật. Dùng BM25 + dense; cần tạo bộ đo riêng. ViRanker và bài Oracle (2505.18366) đều ghi nhận truy vấn ngắn làm tăng mơ hồ.
- **Câu hỏi khía cạnh (hồ sơ, phí, điều kiện)**: phần "cần giấy tờ gì / lệ phí" là nhiễu cho việc chọn thủ tục. Tách cụm khía cạnh khỏi truy vấn trước khi truy hồi (hoặc chỉ mục nhiều trường). Giả thuyết cần kiểm.

---

## 5. Rủi ro và chỗ chưa chắc

1. **Số liệu eval xem trước nhỏ và có thể thiên vị** (n=81 trong kho; 2 câu từ khoá; câu có thể sinh từ tên thủ tục). Mọi nhận định về "BM25 đã mạnh" cần xác nhận lại trên bộ eval đầy đủ.
2. **Chưa có bài nào về chọn thủ tục hành chính công tiếng Việt.** Bằng chứng gần nhất: pháp luật tiếng Việt (2412.00657, 2609.39189), pháp luật Trung Quốc (2610.24478), ngân hàng song ngữ (2610.22652). Chuyển giao sang kho thủ tục là giả định.
3. **Nhiều bài 2026 là preprint ít phiếu**, một số đánh giá nhỏ hoặc tự đánh giá (2610.22652, 2611.25754, 2610.35045). Tôi chỉ lấy ý tưởng và số liệu kèm cảnh báo, không coi là chuẩn.
4. **Từ chối ở K≈3.900**: ADAPT chỉ kiểm tới K=14; Magnitude Mirage đo bằng AUROC khiêm tốn (0,55-0,75). Chưa có bằng chứng ngưỡng điểm đủ tin cậy trên kho lớn; có thể phải thêm bộ phân loại hoặc kiểm tra tầng reranker/LLM. Nên đặt mục tiêu bằng số đo thực, không hứa trước.
5. **Nhãn mơ hồ giữa thủ tục anh em**: khi câu hỏi không nêu cấp/đối tượng, nhiều thủ tục cùng hợp lệ nhưng gold chỉ có 1 mã. Âm "anh em" sinh ra từ truy vấn thiếu dấu hiệu phân biệt thực chất là âm giả; phải sinh truy vấn có nêu dấu hiệu phân biệt, hoặc dùng nhiều dương.
6. **Chênh lệch giữa các quy tắc đào âm**: 2505.18366 chọn âm gần truy vấn hơn dương, còn 2407.15831 loại các âm điểm cao hơn ngưỡng so với dương. Chúng mâu thuẫn; tôi chọn NV-Retriever vì có đo tỉ lệ âm giả và ablation rõ hơn, nhưng chưa tự kiểm trên dữ liệu này.
7. **Mô hình tiếng Việt cụ thể** (embedding/reranker chuyên biệt ngoài BGE-M3, ViRanker, PhoRanker) chỉ được kiểm gián tiếp qua VN-MTEB (bản dịch) và MMARCO-VI (benchmark của chính tác giả ViRanker). Chưa có số liệu trên thủ tục hành chính; phải tự đo.
8. **Con số chi phí/VRAM/thời gian trên Kaggle là ước tính của tôi**, chưa chạy thử. Cần một lần chạy thử nhỏ trước khi cam kết lịch.
9. **Giấy phép và dữ liệu**: chưa kiểm giấy phép của các checkpoint, và việc dùng LLM thương mại để sinh dữ liệu huấn luyện có thể có điều khoản riêng [chưa xác minh].
