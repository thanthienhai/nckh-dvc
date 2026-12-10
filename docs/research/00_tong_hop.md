# Tổng hợp hướng nghiên cứu: chọn thủ tục và chọn bước

Ngày 2026-12-04. Tổng hợp từ 4 báo cáo cùng thư mục (01 chọn thủ tục, 02 chọn bước, 03 công thức huấn luyện, 04 baseline truy hồi). Đã kiểm 58 arXiv ID được trích: đều tồn tại và tiêu đề khớp mô tả. Chưa kiểm được: số liệu bên trong từng bài (đó là phần các agent đã đọc PDF).

## Kết luận
Chia bài toán thành hai tầng, vì nút thắt của mỗi tầng khác nhau:

| Tầng | Việc | Nút thắt đo được / nêu trong tài liệu |
|---|---|---|
| 1. Chọn thủ tục | hybrid truy hồi → reranker → từ chối theo chênh điểm | BM25 trên 81 câu: R@10 ≈ 89–93% nhưng R@1 chỉ ≈ 70% (hai cấu hình dùng nội dung đầy đủ còn 46–52% R@1). Cần cải thiện thứ hạng 1 và từ chối, không phải độ phủ. |
| 2. Chọn bước | phân loại chỉ số bước (có nhánh, hỏi lại, abstain) trên nhóm `numbered` | **Chưa có nhãn bước thật.** Nhãn từ bộ tách là nhãn máy; train và test cùng nguồn nhãn thì điểm cao là giả. |

Phần chọn bước là đóng góp nghiên cứu chính và cũng là rủi ro lớn nhất, vì không có dataset công khai nào đo đúng việc này (báo cáo 02 không tìm thấy bài định vị bước trong văn bản quy trình thuần).

## Đường đi đề xuất
**Giai đoạn 0 (làm trước, rẻ):**
- Lấy đủ `dvc-arc-eval` (cần token HF) và xem các loại mẫu đa lượt. Nếu nó đã có nhãn bước thì kế hoạch ở dưới đổi.
- Gán tay 200–300 mẫu cho chọn bước, hai người gán độc lập, báo kappa. Chốt quy ước "bước hiện tại" (vừa xong bước k hay đang ở bước k+1).
- Viết 50–150 câu hỏi do người thật viết làm dev/test, vì câu sinh bằng LLM dài hơn và dễ hơn câu thật.

**Giai đoạn 1: chọn thủ tục (khoảng 0,5–1 ngày cho bản A, ước lượng):**
tách từ tiếng Việt, BM25 + BGE-M3 (dense và sparse), reranker top-30, từ chối theo chênh điểm top-1 và top-k. Thêm reranker fine-tune LoRA với âm khó chỉ khi bản A chưa đủ.

**Giai đoạn 2: chọn bước:**
baseline vị trí và TF-IDF, cross-encoder chấm từng bước, rồi Qwen3-4B QLoRA xuất JSON `{nhánh, bước hiện tại, bước kế | hỏi lại | abstain}`. Chỉ dùng 1.916 thủ tục `numbered`. So mô hình nhỏ với mô hình lớn gọi qua prompt làm mốc.

**Giai đoạn 3:** hỏi lại và từ chối huấn luyện tường minh (kèm phản mẫu khó), rồi đánh giá đầu-cuối và ablation.

Dữ liệu huấn luyện: sinh câu hỏi gắn với từng bước cố định, kiểm vòng đi-vòng-về bằng mô hình khác họ, RAFT rút gọn (1 thủ tục đúng + vài thẻ nhiễu lấy từ thủ tục gần nhất + một phần mẫu bỏ thủ tục đúng).

## Chi phí (ước lượng của agent, chưa chạy thử)
Qwen3-4B QLoRA, ~8 nghìn mẫu × ~2 nghìn token, 2 epoch ≈ 32 triệu token ≈ 12 giờ trên 2×T4 (dao động 8–24 giờ). Cần đo thông lượng thật ở 50 bước đầu trước khi cam kết. Giới hạn giờ GPU hằng tuần của Kaggle chưa xác minh.

## Điều cần thận trọng
1. **Eval trượt kho:** 19/100 câu eval trỏ tới thủ tục không có trong kho, nên R@10 tối đa trên 100 câu chỉ ≈ 81%. Tách riêng nhóm này khi báo cáo.
2. **n nhỏ:** 81 câu khớp, khoảng tin cậy 95% của R@10 rộng 11–12 điểm. Chênh lệch giữa các biểu diễn BM25 nằm trong nhiễu; các câu `keyword_short` (1 câu khớp) và `aspect_*` (4 câu) không kết luận được.
3. **Thủ tục gần trùng tên:** bỏ phần trong ngoặc, 172 nhóm gồm 367 thủ tục (9,3% kho) trùng tên; ngưỡng Jaccard ≥ 0,9 cho 399 nhóm (22,3%, cận dưới). Nhưng ở cấu hình tên + lĩnh vực chỉ 4/24 lỗi hạng 1 do nhầm "anh em", nên lỗi hạng 1 chủ yếu do diễn đạt và đồng nghĩa. Hai báo cáo đếm "anh em" theo hai cách (2/81 so với 8/81 gold); số 8/81 dùng cách gộp bỏ ngoặc, rộng hơn.
4. **Bằng chứng ngoại lai:** không có bài nào về thủ tục hành chính công tiếng Việt. Bằng chứng gần nhất là pháp luật tiếng Việt/Trung, ngân hàng song ngữ, hội thoại tiếng Anh/Trung. Nhiều bài 2026 là preprint ít phiếu.
5. **Chưa chạy dense baseline:** HF chặn (429), nên BGE-M3 chưa được đo trên dữ liệu này. Mọi dự đoán "dense sẽ tốt hơn BM25" mới là từ tài liệu.
6. **Chưa rõ bên nào thắng giữa encoder và SFT cho chọn bước** (bằng chứng encoder chỉ tiếng Anh, lĩnh vực khác).
7. **Chưa xác minh:** giấy phép checkpoint, điều khoản dùng LLM thương mại để sinh dữ liệu huấn luyện, độ ổn định fp16 của một số mô hình trên T4.
