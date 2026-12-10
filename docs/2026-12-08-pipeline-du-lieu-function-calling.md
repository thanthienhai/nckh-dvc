# Pipeline sinh và kiểm định dữ liệu function calling cho chatbot dịch vụ công

> Tổng hợp các trao đổi ngày 08/12/2026 về việc chuyển từ bộ dữ liệu Q&A sang bộ dữ liệu function calling, phục vụ viết paper.
>
> - Bộ prompt đã viết nằm ở [`prompts/`](../../prompts/), có hai bản [`vi/`](../../prompts/vi/) và [`en/`](../../prompts/en/). **Chưa prompt nào được chạy thử với LLM.**
> - Các con số trích từ paper chủ yếu lấy từ abstract và bản tóm tắt. Cần đối chiếu bản gốc trước khi đưa vào paper.

## Mục lục

0. [Tóm tắt nhanh](#0-tóm-tắt-nhanh)
1. [Bối cảnh và ràng buộc](#1-bối-cảnh-và-ràng-buộc)
2. [Định dạng dữ liệu hiện tại](#2-định-dạng-dữ-liệu-hiện-tại)
3. [Đánh giá 32 mẫu pilot](#3-đánh-giá-32-mẫu-pilot)
4. [Định vị đóng góp của paper](#4-định-vị-đóng-góp-của-paper)
5. [Phạm vi đã chốt](#5-phạm-vi-đã-chốt)
6. [Pipeline tổng thể (S0–S6)](#6-pipeline-tổng-thể-s0s6)
7. [Sinh ngữ cảnh cho câu hỏi](#7-sinh-ngữ-cảnh-cho-câu-hỏi)
8. [Ngữ cảnh dạng đoạn chat](#8-ngữ-cảnh-dạng-đoạn-chat)
9. [Dùng nhiều LLM](#9-dùng-nhiều-llm)
10. [Vận hành khi chỉ dùng chat app](#10-vận-hành-khi-chỉ-dùng-chat-app)
11. [Bộ prompt](#11-bộ-prompt)
12. [Ba phương án triển khai](#12-ba-phương-án-triển-khai)
13. [Thiết kế thí nghiệm cho paper](#13-thiết-kế-thí-nghiệm-cho-paper)
14. [Việc cần làm tiếp](#14-việc-cần-làm-tiếp)
15. [Câu hỏi còn mở](#15-câu-hỏi-còn-mở)
16. [Tài liệu tham khảo](#16-tài-liệu-tham-khảo)

---

## 0. Tóm tắt nhanh

- **Hướng đi đúng:** sinh dữ liệu có người kiểm tra (human-in-the-loop) và dùng ứng viên nhiễu khó. Nhưng "LLM sinh + người duyệt + nhiễu khó" tự nó **chưa đủ mới**, vì APIGen, ToolACE và Hammer đã làm phần lớn. Đóng góp nên nằm ở ba chỗ:
  - cách xây tập ứng viên kiểm soát được độ khó và tránh nhãn sai;
  - đặt công sức con người đúng chỗ;
  - thí nghiệm chứng minh từng thành phần có tác dụng.
- **32 mẫu pilot có lỗi hệ thống:** 31% câu hỏi dùng câu phủ định để loại trừ thủ tục khác, do prompt cũ cho LLM thấy tên các thủ tục nhiễu. Ngoài ra có ứng viên gần trùng gây nguy cơ nhãn `tu_choi` sai, và nhãn bước dồn vào B1–B2.
- **Pipeline đề xuất (S0–S6):**
  - chuẩn hoá kho thủ tục (lớp tương đương, facet, giai đoạn bước);
  - đồ thị nhầm lẫn nhiều góc nhìn thay cho gom cụm;
  - sinh câu hỏi trước, khi chưa có danh sách nhiễu nên LLM không thể thấy nhiễu;
  - tập ứng viên động dựng theo từng câu hỏi (lọc theo đáp án đúng, conformal prediction);
  - kiểm tra nhiều tầng (luật → giải mù bằng nhiều LLM → người duyệt mẫu bất đồng);
  - vòng lặp lấy lỗi của model để sinh vòng sau.
- **Phạm vi đã chốt:** một lượt hội thoại; mọi ngữ cảnh nằm trong tin nhắn của người dùng; mỗi câu hỏi chỉ hỏi về một bước. Ngữ cảnh có hai hình thức: **lời tự kể** hoặc **đoạn chat dán vào**, sinh từ cùng một **khung ngữ cảnh** có cấu trúc. Trong phần ứng viên, mỗi thủ tục là một khối riêng. Bộ dữ liệu có cả **mẫu không có đáp án** (bỏ đích, retriever bỏ sót, câu ngoài phạm vi).
- **Nhiều LLM:** xoay vòng app sinh; hội đồng giải mù gồm các model khác họ; thác rẻ → đắt → người; chấm theo checklist; xếp hạng có đảo thứ tự. Không model nào được chấm sản phẩm của chính nó.
- **Bộ prompt:** đã viết 10 file (00a, 00b, 01–08), mỗi file có bản Việt và bản Anh dùng chung khoá JSON. Còn cần viết prompt 09–12 và script lấy mẫu khung ngữ cảnh.
- **Phần lõi và phần mở rộng:** paper tập trung vào một luận điểm (cách sinh cũ làm lộ đáp án; giấu nhiễu, `Eq` và tập ứng viên dựng theo câu hỏi chữa được điều đó, đo trên câu hỏi thật). Đoạn chat, phần lớn các phương án nhiều LLM, conformal và phủ theo cặp là phần mở rộng. Xem [mục 4](#4-định-vị-đóng-góp-của-paper).
- **Ba cổng kiểm tra phải qua trước:** dữ liệu câu hỏi thật, ngân sách token, sinh lại 32 mẫu. Kết quả quyết định giữ hay bỏ một số thành phần. Xem [mục 14](#14-việc-cần-làm-tiếp).

---

## 1. Bối cảnh và ràng buộc

- **Chuyển bài toán:** từ hỏi đáp tự do (Q&A) sang dạng function calling. Input là câu hỏi của người dân cộng danh sách ứng viên (các thủ tục, mỗi thủ tục kèm các bước). Output là JSON chọn thủ tục và bước, hoặc từ chối.
- **Mục tiêu:** viết paper. Vấn đề: hiện chủ yếu dùng LLM sinh một lần, nên thiếu đóng góp và chất lượng dữ liệu không tốt.
- **Ràng buộc vận hành:**
  - LLM sinh dữ liệu qua **chat app** (dán prompt vào giao diện chat), **không dùng API**;
  - có Colab/H100 để chạy model mở và huấn luyện;
  - model đích là Qwen3.5-0.8B + LoRA, `max_length: 4096` token (theo `configs/pilot_lora.yaml`). Giới hạn này **phải nâng lên ít nhất 8192** vì ứng viên giờ hiển thị đủ các bước, xem [mục 2](#2-định-dạng-dữ-liệu-hiện-tại).
- **Ý tưởng ban đầu của bạn:**
  - pipeline human-in-the-loop để sinh và kiểm định;
  - chọn ứng viên nhiễu bằng gom nhóm, cho phép một thủ tục thuộc nhiều nhóm;
  - hoặc dùng công thức/cách khác để tạo nhiều ứng viên khó (RAG, độ tương đồng…);
  - số ứng viên không cố định mà thay đổi theo tiêu chí.

---

## 2. Định dạng dữ liệu hiện tại

Theo `train.jsonl`, `scripts/xay_dataset.py` và `prompt_sinh_mau.txt`. Bộ pilot đã được lắp lại ngày 10/12/2026 với các bước **đầy đủ**; bản cũ (cắt 150 ký tự đầu, tối đa 5 bước) lưu ở `data/processed/pilot/ban_cat_150/`.

- **System prompt:**
  > Bạn chọn thủ tục đúng cho câu hỏi của người dân và bước họ đang cần, chỉ trong các ứng viên được đưa ra. Chỉ trả về JSON: `{"hanh_dong": "tra_loi" | "tu_choi", "ma": ..., "buoc": ...}`. Nếu không ứng viên nào phù hợp thì `hanh_dong` là `tu_choi`, `ma` và `buoc` là null.
- **User:** gồm hai phần, `CÂU HỎI:` và `ỨNG VIÊN:`. Phần ứng viên có 5 thủ tục. **Mỗi thủ tục là một khối riêng**, các khối cách nhau một dòng trống:

  ```
  CÂU HỎI:
  <câu hỏi của người dân>

  ỨNG VIÊN:
  [<mã 1>] <tên thủ tục 1>
  B1: <nguyên văn bước 1>
  B2: <nguyên văn bước 2>
  ... (đủ mọi bước của thủ tục)

  [<mã 2>] <tên thủ tục 2>
  B1: ...
  ...

  (tiếp tục đến thủ tục thứ 5)
  ```

  - Dòng đầu của khối: `[mã] tên thủ tục`.
  - Các dòng sau: mỗi bước một dòng `B<n>: <nội dung>`. **Lấy đủ mọi bước, mỗi bước nguyên văn**, không cắt ký tự và không giới hạn số bước (chỉ gộp khoảng trắng thừa).
  - Bước của thủ tục nào chỉ nằm trong khối của thủ tục đó.
  - Thứ tự các khối đã xáo, nên vị trí không cho biết khối nào là đáp án.
- **Assistant:** có hai loại mẫu.
  - *Có đáp án:* thủ tục đích nằm trong 5 ứng viên → `{"hanh_dong": "tra_loi", "ma": "<mã đích>", "buoc": <bước>}`.
  - *Không có đáp án:* không ứng viên nào đúng → `{"hanh_dong": "tu_choi", "ma": null, "buoc": null}`.
- **Mẫu không có đáp án trong pilot:** chỉ có một kiểu. Bỏ thủ tục đích khỏi 5 ứng viên, thay bằng thêm một nhiễu gần, giữ nguyên câu hỏi. Tỉ lệ đặt trong script là 15% (`TI_LE_TU_CHOI`), cho ra 6/32 mẫu. Bộ dữ liệu mới giữ loại mẫu này và mở rộng thành ba kiểu, xem [mục 5](#5-phạm-vi-đã-chốt).
- **Prompt sinh câu hỏi cũ:**
  - LLM được xem thủ tục đích, các bước, bước mục tiêu, kiểu câu (`ngan` / `ke_chuyen`), và **tên 3 thủ tục gần giống cần phân biệt**;
  - bước mục tiêu được định nghĩa là "việc họ vừa làm xong **hoặc** đang cần làm, tuỳ ngữ cảnh".
- **Độ dài hiện tại** (40 mẫu train + dev, 5 ứng viên, đo cả ba tin nhắn bằng tokenizer `Qwen/Qwen3-0.6B`, dùng tạm vì cùng họ với model đích):

  | Cách hiển thị bước | Ký tự tin nhắn user (nhỏ nhất / trung vị / lớn nhất) | Token cả mẫu (nhỏ nhất / trung vị / lớn nhất) | Mẫu vượt 4096 token |
  |---|---|---|---|
  | Cắt 150 ký tự, tối đa 5 bước (cũ) | 2.426 / 3.581 / 4.950 | 885 / 1.253 / 1.656 | 0/40 |
  | **Đầy đủ (hiện tại)** | 4.103 / 8.823 / 18.831 | 1.372 / 2.609 / 5.399 | 5/40 |

  Không mẫu nào vượt 8192 token. Khi model đích có tokenizer riêng thì đo lại.

### 2.1. Script dựng dữ liệu sau khi sửa (10/12/2026)

`scripts/xay_dataset.py` đã được viết lại theo luồng ở [mục 6](#6-pipeline-tổng-thể-s0s6). Các file `train.jsonl`, `dev.jsonl` trong `data/processed/pilot/` **chưa** được dựng lại bằng script mới, nên mô tả ở trên (5 ứng viên, một kiểu từ chối) vẫn đúng với dữ liệu đang có.

| Yêu cầu trong tài liệu | Script làm gì |
|---|---|
| Sinh câu hỏi trước, ứng viên sau (S2 → S3) | `chon` chỉ chọn thủ tục đích, bước mục tiêu, kiểu câu. Gói gửi LLM sinh không còn tên thủ tục nhiễu. `lap` dựng ứng viên theo từng câu hỏi |
| Thủ tục đích phủ cả kho | `chon` nhận mọi kiểu tách bước (đánh số, gạch đầu dòng, đoạn văn, một bước) và mọi số bước. Chỉ loại thủ tục nhiều nhánh, số bước không liền nhau, không có bước nào hỏi được, hoặc dài quá nửa giới hạn token. Đủ điều kiện: 3.513/3.662 thủ tục train, 174/184 thủ tục dev (bộ lọc pilot cũ chỉ nhận kiểu đánh số, 3–5 bước) |
| Cân bằng bước mục tiêu | `chon` cân bằng theo vị trí tương đối của bước trong thủ tục: đầu, giữa, cuối (thủ tục một bước không tính). Không cân bằng theo số bước, vì đa số thủ tục chỉ có 2–3 bước nên cách đó dồn 54% bước mục tiêu về bước cuối. Bước ngắn hơn 30 ký tự hoặc là dòng tiêu đề (kết thúc bằng dấu hai chấm) không làm bước mục tiêu. Thử với 200 thủ tục: đầu/giữa/cuối = 66/66/66, cộng 2 thủ tục một bước; theo số bước thì B1–B4 và B5 trở lên = 68/62/30/15/25 |
| Lớp tương đương $\mathrm{Eq}$ | Gộp thủ tục cùng tên và cùng các bước, không phụ thuộc vị trí dấu thanh ("Ủy" = "Uỷ"). Mỗi lớp chỉ hiện một đại diện. Nhóm do người duyệt gộp thêm đọc từ `data/processed/eq_them.json` |
| Cặp chưa qua HITL-1 | Thủ tục cùng tên nhưng khác bước không được làm nhiễu cho nhau |
| Lọc theo đáp án đúng, lấy nhiễu vùng mơ hồ | Có, với $\tau = 0{,}95$. Nguồn nhiễu là láng giềng theo tên cộng với top của retriever |
| $K$ theo tầng độ khó | 4, 6 hoặc 8 ứng viên, tuỳ khoảng cách điểm giữa đích và nhiễu gần nhất. `--k N` để cố định |
| Một nhiễu dễ khác lĩnh vực | Có |
| Ba kiểu mẫu không có đáp án | `bo_dich` (10%), `retriever_bo_sot` (tối đa 5%, chỉ lấy từ câu mà retriever thật sự xếp đích ngoài top 8), `ngoai_pham_vi` (đọc từ `ngoai_pham_vi_*.json`, đầu ra của prompt 05). Chọn theo từng split |
| Nhãn từ chối hợp lệ | Script dừng nếu danh sách ứng viên của mẫu từ chối còn thủ tục cùng lớp hoặc cùng tên với đích |
| Luật L1 trên câu hỏi | Phủ định loại trừ, 5 chữ liên tiếp trùng tên thủ tục, nhắc số bước, số hiệu văn bản, bằng chứng phải là chuỗi con. Câu không đạt bị loại và ghi vào `l1_loai.json` |
| Chặn mẫu vượt giới hạn token | Đếm token cả mẫu bằng tokenizer (mặc định 8192 token, `--max-tokens`). Vượt thì bớt nhiễu dễ, rồi bớt nhiễu điểm thấp nhất, không cắt nội dung. Còn 3 ứng viên mà vẫn vượt thì loại mẫu. Thủ tục chiếm quá nửa giới hạn không được chọn làm đích |
| Metadata từng mẫu | Khoá `meta`: loại mẫu, đích, số ứng viên, tầng độ khó, hạng của đích theo retriever, số token, có cần người duyệt không |

**Hai chỗ dùng tạm:** retriever chấm $s(q, p)$ là BM25 trên tên và các bước; đồ thị nhầm lẫn S1 được thay bằng láng giềng BM25 theo tên. Các ngưỡng (tầng $K$, tham số lấy mẫu) là giá trị gợi ý, chưa hiệu chỉnh.

**Chưa làm được trong script**, vì cần đầu ra của các prompt chưa chạy: facet và giai đoạn bước (prompt 01), tình huống hỏi, khung ngữ cảnh, giải mù (prompt 06), mẫu `hoi_lai`, đoạn chat, conformal.

**Chạy thử trên 40 câu hỏi pilot cũ** (ghi ra thư mục tạm, không đụng dữ liệu thật):
- 21/40 câu bị L1 loại: 12 câu có phủ định loại trừ, 12 câu có 5 chữ liên tiếp trùng tên thủ tục (3 câu dính cả hai). Đây là câu sinh bằng prompt cũ, nên kết quả này khớp với vấn đề 1 ở mục 3.
- 19 câu còn lại thành 16 mẫu có đáp án và 3 mẫu `bo_dich`. Không có mẫu `retriever_bo_sot` vì BM25 xếp đích trong top 8 ở cả 19 câu.
- Tầng độ khó: 10 khó, 4 vừa, 5 dễ. Token mỗi mẫu: 1.919 / 4.316 / 7.429 (nhỏ nhất / trung vị / lớn nhất). Một mẫu phải bớt từ 8 xuống 5 ứng viên để vừa 8192 token; không mẫu nào bị loại vì quá dài.

**Bộ mẫu thử `data/processed/mau_v2/`** (15 thủ tục đích do `chon --n 15 --seed 7` chọn, câu hỏi và 3 câu ngoài phạm vi do Claude viết tay, không phải đầu ra của prompt 03/04/05):
- 18 mẫu: 12 có đáp án, 2 `bo_dich`, 1 `retriever_bo_sot`, 3 `ngoai_pham_vi`. Token mỗi mẫu: 2.027 / 4.662 / 7.802. Bản để đọc là `xem_mau.md` trong cùng thư mục.
- Mẫu `s005` có nhãn chưa chắc đúng: câu hỏi về hỗ trợ chi phí hỏa táng không nói tỉnh nào, nên nhiễu `1.012169` (hỗ trợ hỏa táng ở Thừa Thiên Huế) cũng khớp. Bộ lọc $\tau$ không bắt được vì BM25 chấm đích thấp (câu hỏi dùng chữ "thiêu"). Trường hợp này cần facet ở S2 và giải mù ở S4, là hai phần script chưa có.
- Nhiễu lấy bằng BM25 nhiều chỗ còn lạc đề (ví dụ câu hỏi về hiệp hội doanh nghiệp nhận nhiễu về giải thưởng y tế, giấy phép thuốc lá), nên tầng "khó" hiện chưa thật sự khó.

**Prompt cho chat app và NotebookLM (10/12/2026).** Thư mục [`prompts/webchat/`](../prompts/webchat/) có ba prompt mẫu và hướng dẫn dùng; `scripts/prompt_webchat.py` điền dữ liệu, chia lô, rồi đọc câu trả lời bằng regex. Đây là bản viết mới trong repo, không phải prompt 03/05/06 nói ở [mục 11](#11-bộ-prompt).
- `cau_hoi`: LLM viết một câu hỏi cho mỗi thủ tục đích. Lệnh `doc` kiểm luật L1 và gom mục thiếu hoặc bị loại vào `prompt_lam_lai.txt`.
- `ngoai_pham_vi`: LLM viết câu ngoài phạm vi theo năm loại ở mục S2.
- `giai_mu`: LLM khác giải lại mẫu đã lắp mà không thấy nhãn (mã mục được đổi thành `m001`… để không lộ loại mẫu). Kết quả ghi vào `giai_mu.json`, không tự sửa dữ liệu.
- Mọi câu trả lời theo một khuôn: mỗi mục một dòng, các trường ngăn bằng `@@`.
- Thử một lượt với model Claude đóng vai chat app trên bộ `mau_v2`: 10/10 câu hỏi đọc được, 1 câu bị L1 loại (5 chữ trùng tên thủ tục) và được đưa vào prompt làm lại; 20/20 câu ngoài phạm vi đọc được; giải mù 18 mẫu thì 17 mẫu khớp nhãn và mẫu `s005` bị nêu đúng vì `1.012169` cũng khớp. Chưa thử trên NotebookLM, ChatGPT hay Gemini thật.
- `xay_dataset.py lap` có thêm `--cho-phep-thieu` để lắp khi một số mục chưa có câu hỏi.

**Hai lỗi phát hiện khi dựng bộ mẫu, đã sửa:**
- Hai mã trong kho có dấu cách ở đầu (`" 1.014325"`, `" 1.014489"`): script bỏ dấu cách khi nạp.
- 43 thủ tục một nhánh có số bước không liền nhau (ví dụ 1, 2, 4, do lỗi tách bước): không được chọn làm đích nữa, và phép kiểm bước đích nay so với số bước thật thay vì đếm số bước.

---

## 3. Đánh giá 32 mẫu pilot

32 mẫu gồm 26 `tra_loi` và 6 `tu_choi`. Các số liệu dưới đây đo bằng script, trên bản pilot cũ (cắt 150 ký tự). Câu hỏi và nhãn không đổi khi lắp lại với bước đầy đủ, nên vấn đề 1, 2, 4, 5, 6 vẫn nguyên; riêng phần "bị cắt" của vấn đề 3 đã được xử lý.

| # | Vấn đề | Bằng chứng | Hệ quả |
|---|---|---|---|
| 1 | **Câu hỏi lộ đáp án bằng câu phủ định** | 10/32 câu (31%) chứa "chứ không", "không phải", "chưa phải"… (đếm bằng regex). Ví dụ s000: *"không phải hội nghị liên tôn giáo hay chuyện gia nhập tổ chức nước ngoài"*; s005: *"không làm nhanh và cũng không phải thiết bị đo lường"*; s009, s020 tương tự | Nguyên nhân: prompt cho LLM sinh thấy tên các nhiễu. Người dân thật không viết như vậy. Model học mẹo loại trừ, độ khó chỉ là bề ngoài, điểm trên tập synthetic bị thổi phồng. Giống *annotation artifact* trong dữ liệu NLI do LLM sinh (classifier chỉ nhìn hypothesis đạt 86–96%) |
| 2 | **Phân bố bước lệch** | Nhãn bước: B1 = 9, B2 = 10, B3 = 3, B4 = 4 → 19/26 rơi vào B1–B2 | Model ít học các bước thẩm định, quyết định, trả kết quả |
| 3 | **Ứng viên gần trùng** | s013 có 3 thủ tục "Công nhận ban vận động thành lập hội", khác nhau chỉ ở cấp (trung ương / tỉnh), và thông tin cấp nằm trong nội dung B1; s031 tương tự với quỹ (toàn quốc / cấp xã); s003 có 2 thủ tục trùng tên, chỉ khác "Ủy"/"Uỷ" | Mẫu `tu_choi` (bỏ đích nhưng giữ bản gần trùng) có thể mang nhãn sai. Ở bản cũ, chi tiết phân biệt nằm sau ký tự thứ 150 thì model không thể trả lời từ phần nhìn thấy; đây là lý do bỏ cắt |
| 4 | **Chỉ có một kiểu từ chối** | `tu_choi` chỉ tạo bằng cách bỏ đích | Thiếu câu hỏi ngoài phạm vi và câu thiếu thông tin cần hỏi lại. Hammer ghi nhận có đánh đổi giữa gọi đúng hàm và phát hiện câu không liên quan, nên tỉ lệ từ chối là siêu tham số cần khảo sát |
| 5 | **Sinh một lần, không kiểm tra** | — | Không có số đo chất lượng nào để đưa vào paper |
| 6 | **Định nghĩa nhãn bước cho phép hai cách hiểu** | Prompt cũ ghi "vừa làm xong *hoặc* đang cần làm" | Xem phần dưới |

**Kiểm tra lại riêng nhãn bước (đính chính).**
- Ban đầu tôi nói "cùng tình huống 'vừa nộp xong', có mẫu gán bước $k$, có mẫu gán $k+1$". Đọc lại cả 26 mẫu `tra_loi` thì **hiện tượng này không xuất hiện**. Tôi đã suy ra nó từ câu chữ của prompt, không phải quan sát trong dữ liệu.
- Thực tế: **26/26 mẫu nhất quán**, nhãn luôn là *bước có nội dung trả lời câu hỏi*.
  - 9 mẫu "chưa nộp, hỏi nộp ở đâu" đều gán B1 (s002, s003, s008, s009, s012, s016, s022, s026, s028).
  - 17 mẫu "đã xong bước trước, hỏi khâu đang chờ" đều gán bước tiếp theo. Ví dụ s030: "Cục đã kiểm tra đối chiếu chứng từ rồi, giờ chờ họ trả lời" → B3.
- Ngữ cảnh trong câu hỏi đủ để xác định bước. Rủi ro vẫn còn khi sinh số lượng lớn, vì câu chữ của prompt cũ cho phép hai cách hiểu; nên định nghĩa rõ trong prompt mới vẫn giữ.

**Vấn đề thật phát hiện khi đọc lại: một câu hỏi gộp nhiều bước.**

| Mẫu | Câu hỏi | Nhãn | Bước khác cũng trả lời một phần |
|---|---|---|---|
| s023 | "gửi bổ sung có bị giới hạn thời gian không, **và** sau khi nhận đủ thì bao lâu được điều chỉnh?" | B4 (bổ sung trong 60 ngày) | B5 (điều chỉnh trong 7 ngày) |
| s006 | "sang khâu thẩm định thì Sở Y tế **và tỉnh** làm gì?" | B4 (thẩm định) | có thể cả B5 (Chủ tịch tỉnh phê duyệt) |
| s024 | "chờ thế nào **và chờ tầm bao lâu**" | B2 | B3 (thời hạn 5 ngày để có ý kiến) |

→ Cách xử lý đã áp dụng: xem [mục 5](#5-phạm-vi-đã-chốt).

**Về ý tưởng gom nhóm chồng lấn.** Ý đúng, nhưng gom cụm toàn cục (k-means, HDBSCAN) có hai nhược điểm:
- hai thủ tục rất giống nhau vẫn có thể rơi vào hai cụm khác nhau nếu nằm ở biên cụm;
- cụm không cho biết hai thủ tục giống nhau ở điểm nào.

Đề xuất thay bằng **tập láng giềng gần nhất (kNN) riêng cho từng thủ tục**, kết hợp **gom nhóm theo thuộc tính (facet)**. Cách này tự nhiên cho phép chồng lấn, dễ giải thích, và cho sẵn trục phân tích lỗi (xem [S1](#s1-đồ-thị-nhầm-lẫn-thay-cho-gom-cụm)).

---

## 4. Định vị đóng góp của paper

**Từng mảnh đều đã có người làm:**

| Mảnh | Công trình đã có |
|---|---|
| Pipeline sinh rồi kiểm tra nhiều tầng | APIGen (kiểm tra định dạng → thực thi → ngữ nghĩa); ToolACE (kiểm tra hai lớp: luật + model) |
| Dạy model từ chối, hỏi lại | Hammer (bỏ hàm đúng khỏi danh sách → nhãn rỗng); When2Call (4 hành vi: trả lời thẳng, gọi tool, hỏi lại, từ chối); hạng mục irrelevance của BFCL |
| Nhiễu khó và lọc nhiễu thực ra là đáp án đúng | RocketQA, NV-Retriever (lọc theo điểm của đáp án đúng), SimANS (lấy nhiễu ở vùng mơ hồ) |
| Chia việc giữa người và LLM | CoAnnotating (theo độ bất định), MEGAnno+ |
| Chọn tool liên quan thay vì ngẫu nhiên | ToolFlow (lấy mẫu trên đồ thị tool) |
| Retriever kém trên bài toán tool | ToolRet: model truy xuất tốt nhất chỉ đạt nDCG@10 khoảng 34 |
| Tiếng Việt, dịch vụ công | Hệ QA cho dịch vụ hành chính công (SoICT 2023), VietPSLM (2026), VLQA (pháp luật). Đều là hỏi đáp hoặc sinh câu trả lời, **không phải** chọn thủ tục + bước có từ chối |

**Kết luận: trùng một phần.** Paper đứng được nếu đóng góp là sự kết hợp các mảnh này kèm bằng chứng thực nghiệm:

- **C1 – Tài nguyên dữ liệu:** bộ dữ liệu tiếng Việt dạng function calling, gắn câu hỏi với thủ tục và bước. Tập test do người duyệt 100% và có thêm câu hỏi thật của người dân.
- **C2 – Phương pháp:** xây tập ứng viên dựa trên khả năng gây nhầm lẫn: đồ thị nhầm lẫn nhiều góc nhìn, lọc theo điểm đáp án đúng, số ứng viên thay đổi được hiệu chỉnh bằng conformal prediction, sinh câu hỏi mà LLM không thấy nhiễu. Kèm khung ngữ cảnh có cấu trúc để kiểm soát độ đa dạng.
- **C3 – Phân tích:** ablation từng thành phần; chi phí công người (phút/mẫu) so với chất lượng; phân tích artifact (ví dụ con số 31% câu phủ định).

**Thu hẹp phạm vi.** Luồng đầy đủ có quá nhiều thành phần so với điều kiện làm việc (dán tay qua chat app), và mỗi thành phần thêm vào là một ablation phải chạy. Paper nên xoay quanh một luận điểm: *cho LLM sinh thấy nhiễu thì câu hỏi lộ đáp án; giấu nhiễu, gộp lớp tương đương và dựng tập ứng viên theo câu hỏi thì chữa được, và điều này đo được trên câu hỏi thật.*

| | Phần lõi (làm trước, đủ cho paper) | Phần mở rộng (làm khi còn thời gian) |
|---|---|---|
| S0–S1 | $\mathrm{Eq}$, facet, đồ thị nhầm lẫn, HITL-1 | $\mathrm{conf}$ cập nhật theo model |
| S2 | Giấu nhiễu, 5 tình huống, khung ngữ cảnh tối giản (facet và tiến độ bắt buộc, vài trường tuỳ chọn), lời tự kể | Đoạn chat (mục 8), phủ theo cặp, verbalized sampling, `hoi_lai` |
| S3 | Lọc theo đáp án đúng, lấy nhiễu vùng mơ hồ, $K$ cố định theo tầng độ khó | $K$ bằng conformal, chỉ khi qua cổng token và có đủ câu hỏi thật |
| S4–S5 | L1, giải mù bằng 2–3 bộ giải khác họ (M1, M4, M5), HITL-2 | M2, M3, M6–M10 ở mục 9 |
| S6 | Một vòng huấn luyện | 2–3 vòng, Dataset Cartography |
| Thí nghiệm | RQ1, RQ3, RQ4, RQ5 | RQ2, RQ-C1 đến RQ-C3, RQ-chat |

Venue phù hợp: ACL/EMNLP Findings, LREC-COLING (mảng tài nguyên dữ liệu), hội nghị khu vực (PACLIC, KSE, RIVF, SoICT…).

---

## 5. Phạm vi đã chốt

| Quyết định | Nội dung |
|---|---|
| Số lượt hội thoại | **Một lượt.** Mỗi mẫu gồm một tin nhắn của người dùng và danh sách ứng viên. Không có lịch sử hội thoại hay trạng thái hồ sơ đi kèm |
| Ngữ cảnh | **Nằm hoàn toàn trong tin nhắn người dùng**, dưới hai hình thức: lời tự kể, hoặc đoạn chat dán vào (người A: … người B: …) rồi câu hỏi. Cả hai sinh từ cùng một khung ngữ cảnh |
| Trình bày ứng viên | **Mỗi thủ tục là một khối riêng** trong phần `ỨNG VIÊN:` (dòng `[mã] tên`, rồi các dòng bước của riêng thủ tục đó), các khối cách nhau một dòng trống, thứ tự đã xáo. Không gộp hay trộn bước của nhiều thủ tục. Số khối bằng $K$ của mẫu đó. **Lấy đủ mọi bước, mỗi bước nguyên văn**; không cắt ký tự, không giới hạn số bước, không rút gọn. Khi mẫu quá dài thì giảm số ứng viên, không cắt nội dung (xem [S0](#s0-chuẩn-hoá-kho-thủ-tục-làm-một-lần)) |
| Mẫu không có đáp án | **Có trong cả train, dev và test**, không chỉ mẫu có đáp án. Xem danh sách các kiểu ngay dưới bảng |
| Nhãn bước | Bước có nội dung trả lời câu hỏi |
| Câu hỏi gộp bước | **Khi sinh:** mỗi câu chỉ hỏi về một bước. **Khi đánh giá trên câu hỏi thật:** chấm theo tập bước chấp nhận được (lấy từ `cac_dap_an_chap_nhan` của prompt 06, người xác nhận). Đây là đề xuất mặc định tôi đã áp dụng, có thể đổi |
| Nhiều lượt | Để dành làm phần mở rộng (chi phí sinh và kiểm định khoảng gấp đôi) |
| Chưa xác nhận | Người B trong đoạn chat có bao giờ là chính chatbot không. Nếu có, đó là lịch sử nhiều lượt |

**Các kiểu mẫu không có đáp án.** Cả ba kiểu đều có nhãn `{"hanh_dong": "tu_choi", "ma": null, "buoc": null}`.

| Kiểu | Cách tạo | Nguồn |
|---|---|---|
| Bỏ đích | Lấy một mẫu có đáp án, bỏ thủ tục đích khỏi danh sách ứng viên, thay bằng một nhiễu gần, giữ nguyên câu hỏi | Như pilot (kiểu Hammer) |
| Retriever bỏ sót | Tập ứng viên $C(q)$ do retriever trả về không chứa thủ tục đích. Xảy ra tự nhiên với khoảng $\alpha$ số câu hỏi | [S3](#s3-tập-ứng-viên-động), phần (c) |
| Ngoài phạm vi | Câu hỏi không ứng với thủ tục nào: hỏi quy định chung, phản ánh bức xúc, tra cứu hồ sơ riêng, chuyện không liên quan | Prompt 05 |

- **Điều kiện để nhãn hợp lệ:** danh sách ứng viên không còn phần tử nào của $\mathrm{Eq}(p^{*})$. Nếu còn một bản gần trùng với thủ tục đích thì mẫu đó thực ra có đáp án (lỗi đã gặp ở s013, s031).
- **Tỉ lệ:** bắt đầu từ 15% như pilot. Con số cuối cùng chọn theo kết quả RQ5 (thử 0/10/20/30%).
- **Ghi loại vào metadata** của từng mẫu, để báo cáo F1 từ chối theo từng kiểu.
- **Người duyệt nhiều hơn mẫu thường.** $\mathrm{Eq}$ chỉ được duyệt trên 1–2 nghìn cặp điểm cao nhất, nên một bản gần trùng bị sót sẽ thành nhãn từ chối sai. Vì vậy:
  - dev và test: người duyệt 100% mẫu không có đáp án;
  - train: người duyệt mọi mẫu mà trong danh sách ứng viên còn thủ tục có cặp với $p^{*}$ **chưa qua HITL-1**; phần còn lại kiểm ngẫu nhiên khoảng 20%;
  - cặp nào người duyệt thấy trùng thì gộp ngay vào $\mathrm{Eq}$ và chạy lại kiểm tra cho các mẫu liên quan.
- Mẫu thiếu thông tin (`hoi_lai`) là loại khác, chỉ có khi dùng system prompt 00b. Xem [mục 15](#15-câu-hỏi-còn-mở).

---

## 6. Pipeline tổng thể (S0–S6)

```
Kho thủ tục ─► S0 Chuẩn hoá: lớp tương đương + facet + giai đoạn bước
                 │
                 ▼
          S1 Đồ thị nhầm lẫn nhiều góc nhìn (kNN, tự nhiên chồng lấn)
                 │      ◄── HITL-1: người duyệt CẶP thủ tục
                 ▼
          S2 Sinh ngữ cảnh + câu hỏi (chat app A, chưa có danh sách nhiễu)
                 ▼
          S3 Tập ứng viên động theo câu hỏi (lọc theo đáp án đúng + K bằng conformal)
                 ▼
          S4 Kiểm tra: luật → giải mù (chat app B, C + Qwen + retriever)
                 ▼
          S5 Định tuyến theo mức đồng thuận ──► HITL-2: người duyệt mẫu bất đồng
                 ▼
          S6 Huấn luyện → lấy các cặp model nhầm → đưa lại vào S1 (vòng sau)
```

### S0. Chuẩn hoá kho thủ tục (làm một lần)

- **Lớp tương đương $\mathrm{Eq}(p)$:** gom các thủ tục có nội dung giống nhau (khác mã, khác "Ủy"/"Uỷ", cùng tên và cùng các bước). Hai thủ tục cùng lớp **không bao giờ** được dùng làm nhiễu cho nhau. Khi xây tập ứng viên, mỗi lớp chỉ hiện một đại diện.
- **Trích facet** bằng regex kết hợp LLM (prompt 01), người duyệt một mẫu nhỏ:
  - `thao_tac`: cấp mới, cấp lại, cấp đổi, gia hạn, điều chỉnh, thu hồi, công nhận, đăng ký, thẩm định/phê duyệt, hỗ trợ/chi trả, xác nhận, khác;
  - `doi_tuong`: thứ mà thủ tục tác động tới;
  - `chu_the`: ai nộp hồ sơ;
  - `cap_tham_quyen`: trung ương, tỉnh, huyện, xã;
  - `co_quan`, `pham_vi_dia_ban`, `truong_hop_dac_biet`.

  Phải trích cả từ **nội dung bước**, không chỉ từ tên (ở s013, thông tin về cấp nằm trong B1). Mỗi facet kèm trích dẫn nguyên văn để máy kiểm tra.
- **Gán mỗi bước vào một giai đoạn chuẩn:** `nop_ho_so`, `tiep_nhan_kiem_tra`, `tham_dinh_lay_y_kien`, `quyet_dinh`, `tra_ket_qua`, `bo_sung_hoac_tu_choi`, `khac`. Dùng để cân bằng phân bố bước và chọn tình huống khi sinh câu hỏi.
- **Phần hiển thị của từng thủ tục: lấy đủ.** Mỗi ứng viên hiện tên và **toàn bộ các bước nguyên văn**. Không cắt 150 ký tự đầu, không giới hạn 5 bước, không rút gọn. Cắt cứng là gốc của lỗi ở s013 và s031: chi tiết phân biệt nằm sau chỗ cắt thì model không thể trả lời từ phần nhìn thấy, và nhãn `tu_choi` không kiểm chứng được.
  - Đã sửa trong `scripts/xay_dataset.py` (bỏ `BUOC_CHARS`, `MAX_BUOC_HIEN`). LLM sinh câu hỏi cũng nhận nguyên văn các bước, không còn cắt 700 ký tự.
  - **Cái giá là độ dài.** Trên toàn kho 3.927 thủ tục: tổng ký tự các bước của một thủ tục có trung vị 1.213, phân vị 90 là 3.305, phân vị 99 là 8.081, lớn nhất 21.373. Số bước: trung vị 3, phân vị 90 là 8, lớn nhất 46. Tỉ lệ đo được trên pilot là khoảng 3,4 ký tự mỗi token.
  - **Mẫu quá dài thì giảm số ứng viên, không cắt nội dung.** Thứ tự bỏ: nhiễu dễ trước, rồi nhiễu có điểm nhầm lẫn thấp nhất. Nếu chỉ riêng thủ tục đích đã chiếm quá nửa `max_length` thì không dùng thủ tục đó làm đích trong train, và báo cáo số thủ tục bị loại vì lý do này.
  - **Không để bước huấn luyện tự cắt.** Tokenizer cắt ở `max_length` sẽ bỏ mất các ứng viên cuối, có thể là chính đáp án. Script lắp mẫu đếm token và chặn mẫu vượt giới hạn (đã có, xem [2.1](#21-script-dựng-dữ-liệu-sau-khi-sửa-10122026)).
  - Chưa xử lý: 113 thủ tục có nhiều nhánh, số bước có thể trùng nhau giữa các nhánh khi hiển thị. Hiện chỉ thủ tục một nhánh được chọn làm đích.

### S1. Đồ thị nhầm lẫn (thay cho gom cụm)

Điểm nhầm lẫn giữa thủ tục đích $p^{*}$ và một thủ tục $p$:

$$
c(p^{*}, p) = w_1 \cos\big(\mathbf{e}_{p^{*}}, \mathbf{e}_{p}\big) + w_2\, \widetilde{\mathrm{BM25}}(p^{*}, p) + w_3\, \mathbb{1}\big[\Delta_F(p^{*}, p) = 1\big] + w_4\, \mathrm{conf}(p^{*} \to p)
$$

- $\mathbf{e}$: embedding (bge-m3 hoặc multilingual-e5, chạy local). $\widetilde{\mathrm{BM25}}$: điểm BM25 đã chuẩn hoá, tính trên tên thủ tục đã tách từ.
- $\Delta_F$: số facet khác nhau. $\Delta_F = 1$ là một **cặp tối thiểu (minimal pair)**: nhiễu khó nhất và giải thích được, ví dụ hai thủ tục chỉ khác cấp, hoặc chỉ khác "cấp mới"/"cấp lại".
- $\mathrm{conf}$: tỉ lệ nhầm thực tế, lấy từ lỗi của các bộ giải ở S4 và của model sau mỗi vòng huấn luyện. Ban đầu bằng 0, cập nhật dần, giống cách ANCE làm mới nhiễu khó theo model đang huấn luyện.
- Mỗi thủ tục có tập láng giềng riêng nên tự nhiên chồng lấn. Mỗi cặp được gắn **loại nhầm lẫn** (cấp, hành động, đối tượng, địa bàn, ngữ nghĩa) để báo cáo độ chính xác theo từng loại.

**HITL-1: người duyệt ở mức cặp thủ tục, không duyệt từng mẫu** (prompt 02 làm bản nháp trước). Người duyệt khoảng 1–2 nghìn cặp có điểm $c$ cao nhất và gán một trong ba nhãn:
- trùng nhau → gộp vào $\mathrm{Eq}$;
- phân biệt được nhờ facet X;
- không liên quan.

Một cặp duyệt xong được dùng lại cho hàng trăm mẫu. Facet X và "dấu hiệu người dân sẽ nói" được đưa thẳng vào prompt sinh câu hỏi.

### S2. Sinh câu hỏi (chat app A)

Bước này chạy **trước** khi dựng tập ứng viên. Đầu vào chỉ gồm thủ tục đích $p^{*}$, bước mục tiêu, và facet phân biệt lấy từ S1. Chưa có danh sách nhiễu nào, nên LLM sinh không có gì để loại trừ.

- **Không cho LLM sinh thấy tên nhiễu.** Thay vào đó nó nhận "facet cần thể hiện" (từ S1) và bị cấm dùng câu phủ định để loại trừ thủ tục khác.
- **Định nghĩa lại nhãn bước** (là bước có nội dung trả lời câu hỏi), kèm 5 tình huống tường minh:
  - `chua_bat_dau`: chưa nộp gì, hỏi cách bắt đầu, nộp ở đâu;
  - `hoi_buoc_tiep_theo`: vừa xong bước liền trước, hỏi tiếp theo thế nào;
  - `dang_o_buoc`: biết hồ sơ đang ở giai đoạn này, hỏi ai làm, làm gì;
  - `bi_yeu_cau_bo_sung`: hồ sơ bị trả lại hoặc yêu cầu bổ sung;
  - `nhan_ket_qua`: hỏi về việc nhận kết quả.
- **Mỗi câu chỉ hỏi về một bước** và **tự đủ ngữ cảnh** (tự kể tiến độ).
- **Kiểm soát đa dạng bằng biến**, vì chat app không cho chỉnh temperature/seed. Chi tiết ở [mục 7](#7-sinh-ngữ-cảnh-cho-câu-hỏi) và [mục 8](#8-ngữ-cảnh-dạng-đoạn-chat).
- **Mức đủ thông tin:** `day_du`, hoặc `thieu` (cố ý bỏ một facet quyết định → nhãn `hoi_lai` kèm câu hỏi lại). Theo When2Call.
- **Contrast set** (Gardner et al., 2020): cặp câu gần như giống hệt, chỉ khác một facet (khác thủ tục) hoặc chỉ khác tiến độ (khác bước). Đưa vào tập test.
- **Câu hỏi thật:** nếu bộ Q&A cũ (data chinhsach.chinhphu.vn) có câu hỏi thật của người dân, dùng làm ví dụ văn phong. Quan trọng hơn, gán nhãn thủ công khoảng 300 câu làm **tập test ngoài phân phối** và tập hiệu chỉnh conformal.
- **Câu ngoài phạm vi** (prompt 05): hỏi quy định chung, chỉ phản ánh bức xúc, tra cứu hồ sơ riêng, chuyện không liên quan, nhờ tư vấn cá nhân → `tu_choi`.

### S3. Tập ứng viên động

Bước này chạy **sau** S2, vì mọi công thức dưới đây đều cần câu hỏi $q$. $s(q, p)$ là điểm của retriever giữa câu hỏi $q$ và thủ tục $p$.

- **Nguồn nhiễu:** hợp của hai tập. Một là láng giềng của $p^{*}$ trong đồ thị S1 (không phụ thuộc $q$). Hai là các thủ tục retriever xếp cao nhất cho $q$.
- **Chấm điểm:** mọi nhiễu trong hợp này được tính $s(q, p)$, rồi đi qua (a), (b), (c).

**(a) Lọc nhiễu có điểm quá gần đáp án đúng** (NV-Retriever, TopK-PercPos), để loại các nhiễu thực ra cũng đúng (false negative):

$$
\mathcal{N}(q) = \big\{\, p \notin \mathrm{Eq}(p^{*}) \;:\; s(q, p) \le \tau \, s(q, p^{*}) \,\big\}, \qquad \tau \approx 0.95
$$

**(b) Lấy nhiễu trong vùng "mơ hồ"** (SimANS). Không lấy nhiễu có điểm cao nhất (dễ là false negative), mà rút ngẫu nhiên với xác suất cao nhất ở quanh điểm của đáp án đúng:

$$
\Pr(p \mid q) \propto \exp\!\Big(-a \big(s(q,p) - s(q,p^{*}) - b\big)^{2}\Big), \qquad p \in \mathcal{N}(q)
$$

**(c) Số ứng viên $K$.** Mặc định của phần lõi là **$K$ cố định theo tầng độ khó** (ví dụ 4, 6, 8, chọn theo khoảng cách điểm giữa $p^{*}$ và nhiễu gần nhất). $K$ bằng conformal prediction dưới đây là phần mở rộng, chỉ dùng khi thoả hai điều kiện:
- **Cổng token:** đo bằng tokenizer của Qwen, với $K_{\max}$ dự kiến, phần lớn mẫu vẫn nằm trong `max_length` đã chọn. Với bước đầy đủ, riêng 5 ứng viên đã có trung vị 2.609 token và lớn nhất 5.399 token (5/40 mẫu vượt 4096). Suy ra thô, $K = 8$ cần khoảng 4.200 token ở trung vị và $K = 12$ khoảng 6.300, nên phải nâng `max_length`. Nếu $K_{\max}$ phải hạ xuống gần 5 thì $K$ gần như không còn động và bảo đảm $1-\alpha$ mất ý nghĩa.
- **Cổng câu hỏi thật:** có đủ câu hỏi thật đã gán nhãn để làm tập hiệu chỉnh (khoảng 300 câu).

Không qua một trong hai cổng thì dùng $K$ theo tầng, và mẫu "retriever bỏ sót" lấy từ các câu mà top-$K$ của retriever không chứa $p^{*}$.

**Cách tính bằng conformal.** Lấy $n$ câu hỏi đã được người duyệt làm tập hiệu chỉnh. Gọi $s_{(1)} \le \dots \le s_{(n)}$ là điểm retriever của thủ tục đúng trên tập này, đã sắp xếp tăng dần:

$$
\hat{\lambda} = s_{(k)},\; k = \lfloor (n+1)\alpha \rfloor, \qquad C(q) = \{\, p : s(q,p) \ge \hat{\lambda} \,\}, \qquad \Pr\big(p^{*} \in C(q)\big) \ge 1 - \alpha
$$

$$
K(q) = \min\big(K_{\max},\; \max(K_{\min},\, \lvert C(q) \rvert)\big)
$$

- Câu dễ cho tập nhỏ, câu mơ hồ cho tập lớn. Đây là "số ứng viên động theo tiêu chí", nhưng có bảo đảm thống kê.
- Bảo đảm trên chỉ đúng khi câu hiệu chỉnh và câu thật có cùng phân phối, nên tốt nhất dùng câu hỏi thật làm tập hiệu chỉnh.
- Cắt ở $K_{\max}$ vì giới hạn ngữ cảnh của model 0.8B. Việc cắt làm yếu bảo đảm $1-\alpha$, cần ghi rõ trong paper.
- **Hệ quả có lợi:** khoảng $\alpha$ câu hỏi có $C(q)$ bỏ sót đáp án đúng. Các câu này thành mẫu `tu_choi` tự nhiên, đúng phân bố lỗi thật của retriever, bổ sung cho mẫu `tu_choi` tổng hợp kiểu Hammer.
- Nhãn `tu_choi` chỉ hợp lệ khi tập ứng viên **không còn phần tử nào** của $\mathrm{Eq}(p^{*})$.
- Thêm 1–2 nhiễu dễ (khác lĩnh vực) để model không học kiểu "mọi ứng viên đều giống nhau".
- **Câu ngoài phạm vi** (prompt 05) không có $p^{*}$, nên bỏ qua (a) và (b). Tập ứng viên là $C(q)$ của retriever, cắt theo $K_{\min}$ và $K_{\max}$ như trên.
- **Cặp đối chứng** (prompt 04): hai câu trong cặp dùng chung một tập ứng viên, và tập này phải chứa thủ tục đích của cả hai câu.

### S4–S5. Kiểm tra nhiều tầng và định tuyến cho người

- **L1 – luật (script):**
  - JSON hợp lệ;
  - không có cụm 5 chữ liên tiếp trùng tên thủ tục;
  - không nhắc số bước;
  - regex câu phủ định;
  - không có số hiệu văn bản hay số tiền bịa;
  - các cụm bằng chứng phải là chuỗi con của câu hỏi;
  - chi tiết phân biệt phải có trong tên hoặc nội dung các bước của ứng viên (có trường hợp văn bản thủ tục không ghi, khi đó cặp không phân biệt được từ đầu vào);
  - cả mẫu không vượt `max_length` tính bằng token; vượt thì giảm số ứng viên, không cắt nội dung.
- **L2 – giải mù (round-trip consistency**, theo Alberti et al. 2019 và Promptagator):
  - đưa cho bộ giải đúng input model sẽ thấy: câu hỏi + ứng viên đã xáo, không có nhãn;
  - bộ giải gồm **các chat app khác app đã sinh** (LLM có xu hướng ưu ái output của chính mình, Panickssery et al. 2024), Qwen baseline chạy local, và top-1 của retriever;
  - yêu cầu trả `ma`, `buoc`, và **mọi đáp án chấp nhận được**, để phát hiện câu mơ hồ.
- **L3 – định tuyến theo mức đồng thuận** (theo CoAnnotating). Gọi $J$ là tập bộ giải, $\hat{y}_j$ là đáp án của bộ giải $j$, $y$ là nhãn dự kiến:

$$
r = \frac{1}{\lvert J \rvert} \sum_{j \in J} \mathbb{1}\big[\hat{y}_j = y\big], \qquad \text{độ khó} = 1 - r
$$

| Tình huống | Xử lý |
|---|---|
| $r = 1$ | Nhận tự động, gắn nhãn "dễ". Người kiểm ngẫu nhiên 10% để ước lượng precision |
| $0 < r < 1$ | Chuyển người duyệt. Đây là nhóm mẫu quý nhất: hoặc khó nhưng hợp lệ, hoặc có lỗi |
| $r = 0$ và các bộ giải cùng chọn $y' \ne y$ | Chuyển người duyệt. Nghi nhãn sai hoặc false negative → sửa nhãn hoặc gộp vào $\mathrm{Eq}$ |
| Nhãn là `tu_choi` | Theo quy tắc duyệt riêng ở [mục 5](#5-phạm-vi-đã-chốt), kể cả khi $r = 1$ |
| Bộ giải báo nhiều đáp án đều chấp nhận được | Đổi thành mẫu `hoi_lai`, hoặc bỏ. Nếu là nhiều bước của cùng thủ tục → đánh dấu câu hỏi gộp bước |

- **HITL-2:** người chọn một trong năm hành động: nhận / sửa câu / sửa nhãn / mơ hồ → `hoi_lai` / bỏ, kèm **mã lý do**. Bảng thống kê mã lý do trở thành phần phân tích lỗi trong paper. Cho hai người cùng gán 10–20% số mẫu để tính Cohen's κ hoặc Krippendorff's α.

### S6. Vòng lặp có model tham gia (2–3 vòng)

1. Huấn luyện Qwen v1.
2. Chạy trên tập dev; các cặp thủ tục model nhầm được cộng vào $\mathrm{conf}$ ở S1.
3. Sinh vòng mới nhắm đúng vào các cặp đó.

Giống ANLI và Dynabench (người và model cùng trong vòng lặp). Sau mỗi lần huấn luyện, dùng **Dataset Cartography** (độ tự tin và độ biến thiên qua các epoch) để lọc thêm mẫu nghi sai nhãn cho người duyệt. Báo cáo kết quả theo từng vòng.

### Gợi ý về định dạng function calling

Nếu muốn đúng nghĩa function calling: mỗi ứng viên thành một hàm trong `tools`, tham số `buoc` là enum các bước. Từ chối = không gọi hàm nào; hỏi lại = trả lời bằng văn bản. Cách này khớp với cách BFCL, Hammer, When2Call chấm điểm và với chat template tool của Qwen. Có thể so sánh với định dạng JSON hiện tại như một thí nghiệm phụ.

---

## 7. Sinh ngữ cảnh cho câu hỏi

### 7.1. Hai yêu cầu và nguyên tắc chung

1. **Ngữ cảnh phải đúng với thủ tục.** LLM phải hiểu thủ tục đủ để biết ai được làm, vì sao họ cần làm, và ở mỗi bước người dân thực tế thấy gì. Câu hỏi sinh ra cũng phải thể hiện đúng ngữ cảnh đã định.
2. **Ngữ cảnh phải đa dạng thật**, không chỉ đổi chữ trên bề mặt.

**Nguyên tắc: tách "ngữ cảnh" khỏi "câu chữ".** Script lấy mẫu một *khung ngữ cảnh* có cấu trúc, sau đó LLM viết câu hỏi từ khung đó. Cơ sở:
- M2M và Schema-Guided Dialogue: máy sinh phác thảo có cấu trúc, người viết lại thành lời tự nhiên, nhãn giữ nguyên;
- SODA: từ tri thức có cấu trúc sinh ra câu chuyện, rồi từ câu chuyện sinh hội thoại;
- AttrPrompt: sinh theo thuộc tính đa dạng hơn và ít thiên lệch hơn prompt chỉ ghi nhãn. Ví dụ khi để LLM tự chọn, 68% địa điểm rơi vào Bắc Mỹ.

### 7.2. Lớp 1: Thẻ ngữ cảnh cho từng thủ tục (LLM trích xuất, người duyệt)

Mỗi thủ tục làm một lần; người duyệt theo mẫu, nên công sức được dùng lại cho mọi câu hỏi của thủ tục đó. Đây là nơi LLM phải "hiểu" thủ tục.

| Trường | Nội dung | Nguồn |
|---|---|---|
| `chu_the_hop_le` | Ai được nộp: cá nhân, hộ, doanh nghiệp, HTX, tổ chức tôn giáo… | Văn bản (kèm trích dẫn) |
| `su_kien_kich_hoat` | 3–8 sự kiện đời sống hoặc kinh doanh dẫn đến thủ tục: sinh con, mở xưởng, giấy phép sắp hết hạn… | **Suy luận**, gắn cờ `suy_luan` để người duyệt |
| `muc_dich` | Người dân muốn đạt được gì | Suy luận + văn bản |
| `dieu_kien_phan_biet` | Facet và dấu hiệu, lấy từ prompt 01 và 02 | Đã có |
| `trai_nghiem_theo_buoc` | Với mỗi bước: người dân **thấy gì**. Ví dụ "xuất phiếu hẹn" → "được đưa giấy hẹn"; "thẩm định, lấy ý kiến" → "nghe nói hồ sơ đang được lấy ý kiến các sở" | Văn bản, viết lại bằng lời người dân |
| `bien_co_hop_le` | Những trục trặc mà các bước có đề cập: bổ sung hồ sơ, từ chối… | Văn bản |
| `mau_thuan_can_tranh` | Chi tiết khiến câu hỏi trượt sang thủ tục khác. Ví dụ đã có giấy phép thì thành "cấp lại" | Từ prompt 02; **chỉ dùng để kiểm tra**, không đưa cho LLM viết câu hỏi |

`trai_nghiem_theo_buoc` là trường quan trọng nhất. Nó chuyển ngôn ngữ hành chính của các bước sang cách người dân mô tả tiến độ của mình. Nhờ vậy câu hỏi tự đủ ngữ cảnh mà vẫn tự nhiên, và nhãn bước có căn cứ.

### 7.3. Lớp 2: Không gian đa dạng và lấy mẫu bằng script

Việc lấy mẫu do **script** làm, không để LLM tự chọn. LLM chọn ngẫu nhiên rất kém và có xu hướng sinh ra những thứ "điển hình" nhất (mode collapse; Verbalized Sampling cho thấy nguyên nhân là thiên lệch về tính điển hình trong dữ liệu ưu tiên).

**Các trục phụ thuộc thủ tục** (lấy từ thẻ ở lớp 1): chủ thể, sự kiện kích hoạt, tiến độ (bước mục tiêu), biến cố.

**Các trục không phụ thuộc thủ tục** (danh sách chung, làm một lần, người duyệt):

- **Người hỏi và quan hệ với chủ thể:** chính chủ, con cái hỏi giúp bố mẹ, nhân viên được giao việc, cán bộ thôn hỏi giúp dân. Trục này hay bị bỏ quên nhưng rất thật.
- **Nghề, độ tuổi, mức rành thủ tục và công nghệ.**
- **Vùng:** dùng **34 tỉnh, thành mới** và tên xã, vì từ 1/7/2025 chính quyền địa phương chỉ còn hai cấp (tỉnh, xã).
- **Kênh nộp:** trực tiếp, bưu chính, trực tuyến; chỉ chọn kênh mà thủ tục cho phép.
- **Cảm xúc và độ gấp:** bình thường, sốt ruột, bực bội.
- **Xưng hô và phương ngữ:** Bắc, Trung, Nam ("tui", "tụi mình", "bọn em"…); văn phong `ngan`, `ke_chuyen`, `khong_dau`, `than_mat`.
- **Chi tiết nhiễu:** 0, 1 hoặc 2 chi tiết thật nhưng không liên quan. Shi et al. (2023) cho thấy LLM dễ bị chi tiết thừa đánh lạc hướng, nên trục này dùng để luyện và đo độ bền.
- **Mức đủ thông tin:** `day_du`, hoặc `thieu` (khi đó nhãn là `hoi_lai`).

**Cách lấy mẫu:**

- **Ràng buộc tương thích:** chủ thể là doanh nghiệp thì người hỏi chỉ có thể là giám đốc, kế toán, nhân viên pháp chế…; thủ tục cấp tỉnh thì địa danh và cơ quan phải khớp cấp tỉnh.
- **Phủ theo cặp (pairwise coverage):** dùng kỹ thuật covering array của kiểm thử phần mềm (công cụ PICT hoặc thư viện `allpairspy`) để mọi cặp giá trị giữa hai trục đều xuất hiện ít nhất một lần, với số mẫu nhỏ hơn nhiều so với tổ hợp đầy đủ. *Trong một lượt tìm kiếm, tôi chưa thấy công trình nào dùng covering array cho dữ liệu LLM sinh. Đây là phần mở rộng: phần lõi chỉ cần lấy mẫu ngẫu nhiên có ràng buộc tương thích và hạn mức.*
- **Hạn mức (quota):** cân bằng theo giai đoạn bước, lĩnh vực, loại thủ tục.
- **Số trường phải thể hiện:** mỗi khung có hai loại trường.
  - Trường *bắt buộc*: facet phân biệt và tiến độ.
  - Trường *tuỳ chọn*: chọn ngẫu nhiên 1–3 trường, để độ giàu chi tiết thay đổi giữa các câu, tránh mọi câu đều nhồi đủ thông tin.

**Ví dụ khung ngữ cảnh** cho thủ tục 1.014930 (cấp phép thành lập quỹ):

```json
{
  "thu_tuc": "1.014930", "buoc_muc_tieu": 3,
  "bat_buoc": {
    "facet": ["quỹ hoạt động ở nhiều tỉnh", "xin lần đầu"],
    "tien_do": "đã nộp lên Bộ Nội vụ, cán bộ tiếp nhận không yêu cầu bổ sung, nghe nói đang lấy ý kiến các cơ quan"
  },
  "tuy_chon": {
    "nguoi_hoi": "giáo viên, thành viên ban sáng lập, hỏi thay cả nhóm",
    "su_kien_kich_hoat": "nhóm quyên góp cho trẻ em vùng cao, muốn hoạt động chính danh",
    "cam_xuc": "sốt ruột vì sắp tới đợt phát quà Tết"
  },
  "chi_tiet_nhieu": ["đã lập trang Facebook cho quỹ"],
  "vung": "Đà Nẵng", "xung_ho": "miền Trung, 'tụi mình'",
  "van_phong": "than_mat", "muc_thong_tin": "day_du"
}
```

### 7.4. Lớp 3: Viết câu hỏi từ khung (chat app)

- Prompt 03 nhận khung thay cho các biến rời (vai, văn phong). LLM phải **chép nguyên văn cụm từ làm bằng chứng cho từng trường bắt buộc**, để script kiểm tra được.
- **Verbalized sampling** để bù việc chat app không cho chỉnh temperature: yêu cầu viết 3–5 phiên bản khác nhau, mỗi bản kèm một ước lượng "mức điển hình", bắt buộc có bản ít điển hình. Sau đó chọn bằng prompt 08, hoặc lấy bản ít điển hình nhất vẫn qua được kiểm tra. Paper gốc báo cáo độ đa dạng tăng 1,6–2,1 lần ở tác vụ viết sáng tạo; với dữ liệu của mình cần đo lại.
- **Xoay vòng 2–3 app** khi sinh.
- Với văn phong kể chuyện, có thể làm hai bước theo SODA: viết một đoạn ngữ cảnh ở ngôi thứ ba, rồi chuyển thành tin nhắn ở ngôi thứ nhất. Tốn gấp đôi số lượt dán nên chỉ dùng khi bản một bước kém tự nhiên.

### 7.5. Lớp 4: Kiểm tra "hiểu ngữ cảnh" ở 3 tầng

1. **Khung hợp lệ** (trước khi sinh): script kiểm tra luật tương thích, đối chiếu với `mau_thuan_can_tranh`.
2. **Khôi phục khung** (sau khi sinh): một LLM khác chỉ đọc câu hỏi rồi điền lại các trường (chủ thể, người hỏi, tiến độ, kênh, vùng…). Sau đó so với khung đã lấy mẫu. Đây là kiểm tra round-trip ở mức từng trường, cùng tinh thần với QAGS, QuestEval (đánh giá trung thành bằng hỏi đáp).

$$
\mathrm{SlotAcc} = \frac{1}{\lvert S_{\text{bb}} \rvert} \sum_{s \in S_{\text{bb}}} \mathbb{1}\big[\hat{v}_s = v_s\big]
$$

   $S_{\text{bb}}$ là tập trường bắt buộc, $v_s$ là giá trị trong khung, $\hat{v}_s$ là giá trị khôi phục được. Riêng trường tiến độ phải khôi phục đúng bước mục tiêu. Đếm thêm số chi tiết **có trong câu hỏi nhưng không có trong khung** và mâu thuẫn với thủ tục, tức chi tiết LLM bịa thêm.

3. **Giải mù** (prompt 06).

**Kiểm tra model huấn luyện có đọc ngữ cảnh không:**
- dùng cặp đối chứng của prompt 04, cả loại khác thủ tục lẫn loại khác bước;
- thêm các phép biến đổi: bỏ chi tiết tiến độ (kỳ vọng chuyển sang `hoi_lai`); thêm chi tiết nhiễu, đổi phương ngữ, bỏ dấu (kỳ vọng độ chính xác giữ nguyên);
- báo cáo độ chính xác theo từng trục ngữ cảnh.

### 7.6. Lớp 5: Đo đa dạng và điều chỉnh theo từng lô

- **Độ phủ khung:** entropy theo từng trục, và độ phủ theo cặp:

$$
\mathrm{Cov}_2 = \frac{\big\lvert \{(a_i{=}u,\, a_j{=}v)\ \text{xuất hiện trong dữ liệu}\} \big\rvert}{\big\lvert \{(a_i{=}u,\, a_j{=}v)\ \text{hợp lệ}\} \big\rvert}
$$

- **Đa dạng bề mặt:** distinct-n, Self-BLEU, số cụm 3 chữ mở đầu khác nhau, tỉ lệ nén (MetaSynth dùng).
- **Đa dạng ngữ nghĩa:** Vendi Score trên embedding (bge-m3), với $\lambda_i$ là trị riêng của ma trận tương đồng đã chuẩn hoá $K/n$:

$$
\mathrm{VS} = \exp\Big(-\sum_{i} \lambda_i \log \lambda_i\Big)
$$

  Có thể bổ sung chỉ số dựa trên gom cụm (Chen et al., 2024), và loại các câu gần trùng nhau.
- **Điều chỉnh:** sau mỗi lô, nếu trục nào bị phủ thiếu hoặc chỉ số đa dạng bề mặt tụt, chỉnh hạn mức lấy mẫu và prompt cho lô sau.

### 7.7. Rủi ro cần kiểm soát

- **Rập khuôn khi mô tả người:** Wang et al. cho thấy LLM khi đóng vai một nhóm người dễ mô tả sai và "làm phẳng" nhóm đó. Nên mô tả người hỏi bằng **vai trò và hoàn cảnh** (nghề, quan hệ, tiến độ), không bằng định kiến về dân tộc hay giới. Không gắn phương ngữ với trình độ. Danh sách người hỏi cần người duyệt.
- **Ngữ cảnh trôi sang thủ tục khác:** ví dụ sự kiện kích hoạt hàm ý "cấp lại" thay vì "cấp mới". Có hai lớp chặn: `mau_thuan_can_tranh` và bộ giải mù.
- **Thủ tục đã lỗi thời do bỏ cấp huyện:** dữ liệu vẫn có thủ tục nhắc cấp huyện (ví dụ s006 "hai huyện trở lên"). Cần gắn cờ và kiểm tra ngày hiệu lực của dữ liệu DVC trước khi sinh câu hỏi cho chúng.
- **Lệch phân phối:** lấy mẫu đều cho độ phủ tốt nhưng khác phân bố câu hỏi thật. Nên trộn với phân bố lấy từ câu hỏi thật, và luôn đánh giá trên câu hỏi thật.

---

## 8. Ngữ cảnh dạng đoạn chat

> **Phần mở rộng.** Chỉ làm sau khi phần lõi (lời tự kể) đã có kết quả, và sau khi dữ liệu câu hỏi thật cho thấy người dân có dán đoạn chat. Đoạn chat cũng là thứ tốn token nhất, nên phụ thuộc cổng token ở [mục 14](#14-việc-cần-làm-tiếp).

Người dân hay dán lại tin nhắn Zalo của cán bộ, tin nhắn hệ thống báo trạng thái hồ sơ, hay đoạn bàn bạc trong nhóm gia đình, rồi hỏi "giờ phải làm sao". Đoạn chat được coi là **hình thức thể hiện thứ hai của cùng một khung ngữ cảnh**: khung không đổi thì nhãn không đổi, chỉ cách diễn đạt khác đi.

*Giả định hiện tại:* người A, người B là người hỏi và những người khác (người thân, cán bộ, hàng xóm); đoạn chat được dán vào một tin nhắn duy nhất gửi chatbot. Nếu B có thể là chính chatbot, đó là bài toán nhiều lượt (chưa xác nhận).

### 8.1. Vì sao khó hơn lời tự kể

| Hiện tượng | Bằng chứng từ paper | Hệ quả cho thiết kế |
|---|---|---|
| Thông tin bị chia nhỏ qua nhiều lượt | Laban et al. (ICLR 2026): khi chia một yêu cầu thành nhiều mảnh qua nhiều lượt, năng lực giảm khoảng 15% và độ thiếu ổn định tăng mạnh. Một khi đi sai hướng, model không tự quay lại được | Kiểm soát chủ động: chi tiết nào xuất hiện ở lượt nào |
| Nhiều người nói | Molweni: cách chuyển lượt khó đoán, các mạch trả lời đan chéo nhau | Thêm trục số người nói và vai của từng người |
| Đính chính, mâu thuẫn | Dialogue state tracking: giá trị của một trường có thể bị sửa ở lượt sau | Cần quy tắc gán nhãn khi các lượt mâu thuẫn |
| Chi tiết then chốt nằm giữa đoạn dài | Lost in the Middle | Thêm trục vị trí của chi tiết then chốt |
| Đổi nội dung hội thoại cho khớp mục tiêu khác | CoCo (ICLR 2021): độ chính xác của model theo dõi trạng thái hội thoại giảm tới 30,8 điểm trên hội thoại phản thực; diễn đạt lại câu chữ chỉ làm giảm tối đa 2% | Cặp phản thực là phép thử mạnh nhất cho "hiểu ngữ cảnh" |

### 8.2. Các loại đoạn chat

| Loại | Ai nói chuyện với ai | Chi tiết thường đến từ đâu |
|---|---|---|
| `chat_nguoi_than` | Người hỏi và người thân, bạn bè | Tự kể việc đã làm, đoán mò |
| `chat_can_bo` | Người hỏi và cán bộ một cửa hoặc cán bộ xã; tin nhắn hệ thống báo trạng thái | Trạng thái hồ sơ chính thức, xác định bước |
| `nhom_chat` | Từ 3 người trở lên: nhóm gia đình, HTX, ban trị sự, phòng hành chính công ty | Thông tin rải rác, có lạc đề |
| `chat_trung_gian` | Người hỏi và dịch vụ làm hồ sơ, văn phòng luật | Hướng dẫn, đôi khi sai |

### 8.3. Kế hoạch phân mảnh (script quyết định)

Ngoài khung ngữ cảnh, script lấy mẫu thêm một **kế hoạch phân mảnh**: trường nào xuất hiện ở lượt nào, do ai nói, có hiện tượng gì. Tương tự Laban et al. (chia yêu cầu thành mảnh) và DIALOGIC (sinh mục tiêu trước, LLM sinh hội thoại theo mục tiêu, sau đó kiểm tra và sửa nhãn).

```json
{
  "hinh_thuc": "doan_chat", "loai_chat": "nhom_chat",
  "nguoi_noi": ["Thầy Minh (thư ký)", "Cô Lan (thành viên)"],
  "nguoi_hoi": "một thành viên khác, không có mặt trong đoạn chat",
  "so_luot": 4,
  "phan_bo": [
    {"truong": "facet: phạm vi trong một tỉnh", "luot": 1, "nguoi_noi": "Thầy Minh"},
    {"truong": "tiến độ: đã nộp lên Sở", "luot": 1, "nguoi_noi": "Thầy Minh"},
    {"truong": "tiến độ: bị yêu cầu bổ sung", "luot": 3, "nguoi_noi": "Thầy Minh", "nguon": "trich_tin_nhan_co_quan"}
  ],
  "hien_tuong": ["chi_tiet_nhieu@2"],
  "cau_hoi_cuoi": "toi_gian",
  "dinh_dang_the": "[Tên]: "
}
```

Các trục của kế hoạch phân mảnh:
- **Số lượt:** 2–4, 5–8, hoặc 9–12.
- **Vị trí chi tiết then chốt:** đầu, giữa, cuối.
- **Mức phân mảnh:** dồn vào một lượt, hay rải qua 2–3 lượt.
- **Nguồn thông tin:** người hỏi tự kể, cán bộ, tin nhắn hệ thống, người không có thẩm quyền.
- **Hiện tượng hội thoại:** đính chính ("à nhầm, nộp hôm thứ Ba"), tham chiếu ngược ("cái giấy hôm trước"), lạc đề, tin đồn sai.
- **Câu hỏi cuối:** đầy đủ, hoặc tối giản như "giờ sao ạ?". Câu tối giản buộc model phải đọc đoạn chat.
- **Định dạng thẻ người nói:** `A:`, `Tên:`, `[09:12] Tên:`; các ký hiệu `[Hình ảnh]`, `[Tin nhắn thoại]`, `(Tin nhắn chuyển tiếp)`.

### 8.4. Quy tắc gán nhãn khi các lượt mâu thuẫn

Trong các lượt nói về trường $s$, chỉ xét những lượt có độ tin cậy cao nhất, rồi lấy lượt muộn nhất:

$$
v_s^{\ast} = v_s^{(t^{\ast})}, \qquad t^{\ast} = \max\Big\{\, t \in T_s \;:\; \mathrm{uytin}(t) = \max_{t' \in T_s} \mathrm{uytin}(t') \,\Big\}
$$

$T_s$ là tập lượt nhắc tới trường $s$. Thứ tự độ tin cậy gợi ý: tin nhắn hệ thống hoặc cán bộ > người hỏi tự kể việc mình đã làm > người khác đoán. Quy tắc này phải viết vào hướng dẫn gán nhãn và đưa vào prompt sinh.

**Lưu ý:** đính chính và tin đồn tự nhiên chứa câu phủ định, nên quy tắc "không loại trừ thủ tục khác" chỉ được nới ra khi kế hoạch phân mảnh có hiện tượng này. Đồng thời, tin đồn không nên luôn rơi đúng vào facet phân biệt; nếu không, model sẽ học mẹo "câu có phủ định thì facet nằm ở đó".

### 8.5. Ví dụ input model sẽ thấy

Thủ tục 1.012661 (tách tổ chức tôn giáo trực thuộc, cấp tỉnh), nhãn B2 (Sở xem xét, hướng dẫn bổ sung):

```
CÂU HỎI:
Em dán đoạn chat trong nhóm ban trị sự, anh chị xem giúp:
[Thầy Minh]: Hồ sơ xin tách cơ sở trực thuộc gửi lên Sở tuần trước rồi nha, cơ sở mới chỉ sinh hoạt trong tỉnh mình thôi
[Cô Lan]: Dạ, mai họp em mang thêm ghế nha thầy
[Thầy Minh]: Sáng nay Sở nhắn: "Hồ sơ chưa đầy đủ, đề nghị bổ sung theo hướng dẫn" [Tệp đính kèm]
[Cô Lan]: Vậy giờ mình làm sao thầy?
Giờ bên em phải bổ sung thế nào ạ?

ỨNG VIÊN: ...
```

Facet nằm ở lượt 1, tiến độ đến từ tin nhắn của cơ quan ở lượt 3, lượt 2 là chi tiết nhiễu, và câu hỏi cuối không tự đủ thông tin.

### 8.6. Sinh dữ liệu

- **Prompt mới (12):** nhận khung ngữ cảnh và kế hoạch phân mảnh, trả về JSON gồm danh sách lượt `{nguoi_noi, noi_dung}`, câu hỏi cuối, và bằng chứng `{truong, luot, cum_tu}`. Script kiểm tra mỗi cụm từ có nằm trong đúng lượt đã định, và các đính chính đã định có xuất hiện. Đây là cách phác thảo → diễn đạt (M2M, SGD), kèm kiểm tra rồi sửa (DIALOGIC).
- **Sinh theo cặp:** cùng một khung, sinh một bản lời tự kể và một bản đoạn chat, để so sánh có kiểm soát (cùng nhãn, cùng thông tin, chỉ khác hình thức).
- Văn phong chat lấy cảm hứng từ SAMSum (hội thoại kiểu ứng dụng nhắn tin do người viết): câu ngắn, viết tắt, emoji, ký hiệu tin nhắn thoại.

### 8.7. Kiểm tra

1. **Khôi phục khung theo lượt:** một LLM khác điền lại từng trường, kèm *số lượt* và *người nói*, và phải lấy *giá trị cuối cùng sau đính chính*. So với khung và kế hoạch, giống cách chấm dialogue state tracking.
2. **Kiểm tra ngữ cảnh có cần thiết không:** chỉ đưa câu hỏi cuối, không kèm đoạn chat, cho bộ giải mù. Nếu bộ giải vẫn ra đúng đáp án thì đoạn chat là thừa. Mẫu đó vẫn dùng để train được, nhưng không đưa vào tập test "hiểu ngữ cảnh".
3. **Cặp phản thực kiểu CoCo:** sửa đúng một lượt, giữ nguyên phần còn lại.
   - Tin nhắn của Sở đổi từ "chưa đầy đủ" thành "đã đủ, chuyển thẩm định" → nhãn đổi sang bước thẩm định.
   - Đổi "trong tỉnh" thành "ở nhiều tỉnh" → nhãn đổi sang thủ tục cấp trung ương.

   Đây sẽ là một loại mới của prompt 04.
4. **Giải mù trên toàn bộ input** (prompt 06).

### 8.8. Ngân sách độ dài

- Với bước đầy đủ và 5 ứng viên, một mẫu dài 1.372–5.399 token (trung vị 2.609), tức đã vượt `max_length: 4096` ở 5/40 mẫu khi chưa có đoạn chat. Cần nâng `max_length` lên ít nhất 8192.
- Đoạn chat cộng với số ứng viên nhiều hơn 5 sẽ đẩy input dài thêm; đo lại bằng tokenizer của model đích trước khi chốt.
- Tập train giới hạn khoảng 8 lượt; đoạn chat dài (9–12 lượt) để riêng thành tập test kiểm tra độ bền.

### 8.9. Tỉ lệ trộn gợi ý

- Khoảng **65% lời tự kể, 35% đoạn chat**.
- Trong phần đoạn chat: `chat_can_bo` 40%, `chat_nguoi_than` 30%, `nhom_chat` 20%, `chat_trung_gian` 10%.
- Nếu bộ câu hỏi thật cho thấy người dân dán chat nhiều hay ít hơn, chỉnh theo đó.

---

## 9. Dùng nhiều LLM

> **Phần lõi chỉ dùng M1, M4 và M5.** Các phương án còn lại là phần mở rộng; mỗi phương án thêm vào kéo theo số lượt dán và một ablation.

### 9.1. Các phương án

| Chức năng | Phương án | Cách áp vào pipeline | Cơ sở |
|---|---|---|---|
| **Sinh** | M1. Xoay vòng nhiều app sinh | Mỗi đặc tả giao ngẫu nhiên cho 1 trong 2–3 app; ghi tên app vào metadata | Multilingual Arbitrage (ACL 2025): chia prompt cho nhiều "giáo viên" tăng đa dạng so với một model. Polyglot Teachers: model lớn hơn không chắc sinh dữ liệu tốt hơn |
| | M2. Best-of-N chéo model | Cùng một đặc tả → N app cùng sinh → prompt 08 xếp hạng → giữ câu tốt nhất | CrowdSelect; LLM-Blender (PairRanker) |
| | M3. Sinh → phê → sửa | Prompt 07 chạy trên app khác, trả `cau_hoi_sua`; chỉ áp cho mẫu bị kết luận "sửa" | Mixture-of-Agents; APIGen-MT (hội đồng LLM duyệt kèm vòng phản hồi) |
| **Giải / kiểm tra** | M4. Hội đồng giải mù | Từ 3 bộ giải trở lên, thuộc các họ model khác nhau; đo mức đồng thuận $r$ | PoLL: hội đồng 3 model khác họ tốt hơn một giám khảo lớn, rẻ hơn hơn 7 lần |
| | M5. Thác rẻ → đắt → người | Model mở chạy local giải 100% mẫu → chat app chỉ nhận mẫu bất đồng → người nhận phần còn lại | CoAnnotating, HyPAC |
| | M6. Gộp nhãn có trọng số | Trọng số mỗi LLM tính theo độ chính xác trên tập người duyệt; hoặc Dawid–Skene qua thư viện crowd-kit | Crowd of LLMs (EACL 2026), LMCrowd (COLING 2025) |
| | M7. Tranh luận | Hai app xem đáp án của nhau, phản biện một vòng, rồi mới chuyển người | ChatEval, multi-agent debate. Tốn lượt dán nên chỉ dùng cho nhóm nhỏ |
| **Chấm** | M8. Checklist + 2 giám khảo | Prompt 07 chạy trên 2 app. Mục nào cả hai cùng đánh false là lỗi chắc chắn; mục bất đồng chuyển người | CheckEval: checklist tăng đồng thuận giữa các giám khảo so với thang Likert. TICK |
| **Xếp hạng** | M9. Đảo thứ tự, gộp Borda; xếp hạng app sinh | Prompt 08 chạy 2 lượt với thứ tự đảo ngược. Gộp kết quả thành điểm Elo/Bradley–Terry cho từng app sinh | Nghiên cứu về thiên lệch vị trí; Arena Learning |
| **Nhiễu khó** | M10. Hợp nhất nhiều retriever + LLM phân xử | BM25 + bge-m3 + e5 → gộp bằng RRF → các cặp điểm cao nhất → prompt 02 chạy trên 2 app | RRF; RankGPT; ToolRet |

### 9.2. Các công thức gộp

**Bỏ phiếu có trọng số**, theo mô hình mỗi LLM có một độ chính xác $\pi_j$ đo trên tập người duyệt; $K$ là số lựa chọn:

$$
\hat{y} = \arg\max_{y} \sum_{j \in J} w_j\, \mathbb{1}\big[\hat{y}_j = y\big], \qquad w_j = \log \frac{(K-1)\,\pi_j}{1 - \pi_j}
$$

**Borda**, gộp nhiều lượt xếp hạng ($n$ phương án, giám khảo $j$, lượt $t$):

$$
B(x) = \sum_{j} \sum_{t} \big(n - \operatorname{rank}_{j,t}(x)\big)
$$

**Bradley–Terry**, xếp hạng các app sinh từ kết quả thắng/thua ở prompt 08:

$$
P(i \succ j) = \frac{e^{\beta_i}}{e^{\beta_i} + e^{\beta_j}}
$$

**RRF**, hợp nhất nhiều retriever:

$$
\mathrm{RRF}(p) = \sum_{m \in M} \frac{1}{k + \operatorname{rank}_m(p)}, \qquad k = 60
$$

### 9.3. Cấu hình khuyến nghị khi dùng chat app

1. **Tầng 1, tự động:** 3 model mở khác họ (ví dụ thuộc các họ Qwen, Gemma, Llama) chạy local hoặc trên Colab bằng vLLM, giải mù 100% mẫu bằng prompt 06. Đi kèm kiểm tra tự động L1.
2. **Tầng 2, chat app:** chỉ nhận các mẫu mà tầng 1 không nhất trí hoặc trả lời trái nhãn, cộng 10% mẫu ngẫu nhiên để kiểm tra chéo. Mỗi mẫu được 2 app khác app sinh giải mù. Prompt 07 chạy trên các mẫu bị đánh dấu và một mẫu phân tầng khoảng 15%.
3. **Tầng 3, người:** phần còn bất đồng, cộng kiểm tra ngẫu nhiên.

**Ước tính thô** cho 3.000 câu, lô 10 mục: sinh khoảng 300 lượt dán, tầng 2 giải khoảng 240 lượt, chấm khoảng 90 lượt, tổng khoảng **630 lượt dán**. Nếu chat app cho ngữ cảnh đủ dài, tăng lô của prompt 06 lên 20 sẽ giảm gần một nửa số lượt dán ở bước giải.

### 9.4. Những bẫy cần tránh

- **Lỗi tương quan:** Goel et al. (ICML 2025) cho thấy model càng mạnh càng mắc lỗi giống nhau, và giám khảo chấm cao hơn những model giống mình. Dawid–Skene giả định các annotator mắc lỗi độc lập, điều mà LLM thường vi phạm. Cách xử lý: chọn model khác họ; đo độ đồng thuận (κ) giữa các model trên tập người duyệt; nếu hai model quá giống nhau, giữ một.
- **Model tự ưu ái output của mình:** không model nào được chấm hay giải câu do chính nó sinh.
- **Thiên lệch vị trí:** xáo thứ tự ứng viên ở prompt 06, đảo thứ tự phương án ở prompt 08. Một nghiên cứu năm 2026 ghi nhận việc đảo thứ tự vẫn lật phần lớn phán quyết ở các mục khó, nên mục khó vẫn cần người duyệt.
- **Model sau chat app có thể bị đổi ngầm:** ghi log tên model và ngày cho từng lô.

### 9.5. Nên báo cáo trong paper

- Độ chính xác của từng LLM so với nhãn người.
- Ma trận đồng thuận giữa các LLM.
- Đường cong: hội đồng càng đông thì precision tăng bao nhiêu và tốn thêm bao nhiêu lượt dán, bao nhiêu phút người.
- So sánh các app sinh: điểm Bradley–Terry và tỉ lệ câu được nhận.

---

## 10. Vận hành khi chỉ dùng chat app

- **Quy trình gói prompt:** script xuất "gói" 10–20 mục ra file → dán vào chat → dán JSON trả về vào file → script kiểm tra và nhập vào dữ liệu.
- **Ghi log mỗi gói:** file prompt, ngôn ngữ (vi/en), tên app, tên model hiển thị trên giao diện, ngày, mã gói, nguyên văn đầu ra. Lưu nguyên văn output để công bố kèm paper, bù cho việc không kiểm soát được seed và temperature.
- **Sinh và giải mù ở hai app khác nhau.**
- **Phần còn lại không cần API:** embedding, BM25, reranker, conformal, Qwen và các model mở đều chạy được trên máy hoặc Colab.
- **Điều khoản sử dụng:** một số chat app hạn chế việc dùng output để huấn luyện model hoặc công bố dữ liệu. Nên đọc điều khoản của từng app trước khi công bố dataset. Model mở có giấy phép rõ ràng hơn.
- **Ghi vào phần hạn chế của paper:** model phía sau chat app có thể bị đổi ngầm giữa các đợt sinh.

---

## 11. Bộ prompt

### 11.1. Các file đã viết

Nằm trong [`prompts/vi/`](../../prompts/vi/) và [`prompts/en/`](../../prompts/en/), cùng tên file. Hướng dẫn dùng ở [`prompts/README.md`](../../prompts/README.md).

| File | Bước pipeline | Việc của prompt | Lô gợi ý |
|---|---|---|---|
| `00a_system_2_actions.txt` | Mẫu huấn luyện | System prompt 2 hành động (`tra_loi`, `tu_choi`). Thêm một câu so với bản cũ: "`buoc` là bước có nội dung trả lời câu hỏi" | — |
| `00b_system_3_actions.txt` | Mẫu huấn luyện | Thêm `hoi_lai` và trường `cau_hoi_lai` | — |
| `01_facet_extraction.txt` | S0 | Trích facet và gán giai đoạn cho từng bước, kèm trích dẫn nguyên văn | 10 thủ tục |
| `02_pair_adjudication.txt` | S1, trước HITL-1 | Xác định cặp thủ tục trùng / phân biệt được / không liên quan; facet khác nhau; cách người dân sẽ nói để lộ ra điểm khác; mức dễ nhầm | 15 cặp |
| `03_question_generation.txt` | S2 | Sinh câu hỏi: không thấy nhiễu, 5 tình huống, một bước, tự đủ ngữ cảnh, 4 văn phong, mức đủ thông tin | 10 đặc tả |
| `04_contrast_pair_generation.txt` | S2 (test) | Cặp đối chứng loại `thu_tuc` (khác thủ tục) và loại `buoc` (cùng thủ tục, chỉ khác tiến độ) | 5 cặp |
| `05_out_of_scope_generation.txt` | S2 | Câu ngoài phạm vi → `tu_choi` | 20 mục |
| `06_blind_solver.txt` | S4 – L2 | Giải mù, liệt kê mọi đáp án chấp nhận được, mức tự tin | 10 mẫu |
| `07_quality_judge.txt` | S4 | Checklist đúng/sai k1–k9; kết luận nhận / sửa / bỏ, kèm bản sửa | 10 mẫu |
| `08_listwise_ranking.txt` | Best-of-N | Xếp hạng các phương án; thứ tự được ghi rõ là ngẫu nhiên | 8 mục |

### 11.2. Quy ước

- **Hai bản dùng chung khoá JSON và giá trị enum**, nên một parser đọc được cả hai. Bản tiếng Anh viết hướng dẫn bằng tiếng Anh nhưng yêu cầu **mọi nội dung đầu ra (câu hỏi, lý do, bản sửa) viết bằng tiếng Việt**, và viết trực tiếp chứ không dịch từ tiếng Anh.
- **Điền biến:** thay `{{N}}` và `{{ITEMS_JSON}}` bằng `str.replace`. Không dùng `str.format`, vì prompt có dấu ngoặc nhọn của JSON. `ITEMS_JSON = json.dumps(items, ensure_ascii=False, indent=1)`.
- **Đọc đầu ra:** bỏ khối `` ```json `` nếu chat app tự thêm, `json.loads`, kiểm tra đủ `id` và đúng thứ tự; thiếu `id` nào thì gửi lại riêng các mục đó.

### 11.3. Những thay đổi chính so với prompt cũ

- LLM sinh **không còn thấy tên các thủ tục nhiễu**. Thay vào đó nó nhận "facet cần thể hiện", và bị cấm dùng câu phủ định để loại trừ thủ tục khác. Nói về hoàn cảnh của chính mình ở dạng phủ định vẫn được (ví dụ "chưa có giấy phép nào").
- **Nhãn bước được định nghĩa lại** (là bước có nội dung trả lời câu hỏi), kèm 5 tình huống tường minh.
- **Một bước mỗi câu, tự đủ ngữ cảnh** (chatbot không có lịch sử hội thoại).
- **Thêm các biến để tăng đa dạng:** vai người hỏi, văn phong (gồm không dấu và văn nói), mức đủ thông tin (thiếu thông tin thì sinh kèm câu hỏi lại).
- **LLM phải chép nguyên văn các cụm từ làm bằng chứng** (`bang_chung_facet`, `cum_tu_buoc`), để script tự kiểm tra.

### 11.4. Chọn tình huống từ giai đoạn của bước mục tiêu

| Giai đoạn (đầu ra của 01) | Tình huống |
|---|---|
| `nop_ho_so` | `chua_bat_dau` |
| `tiep_nhan_kiem_tra`, `tham_dinh_lay_y_kien`, `quyet_dinh` | `hoi_buoc_tiep_theo` hoặc `dang_o_buoc` (chia đều; `hoi_buoc_tiep_theo` chỉ dùng khi bước mục tiêu ≥ 2) |
| `bo_sung_hoac_tu_choi` | `bi_yeu_cau_bo_sung` |
| `tra_ket_qua` | `nhan_ket_qua` |

Chọn bước mục tiêu sao cho phân bố giai đoạn cân bằng, không dồn vào B1–B2.

### 11.5. Kiểm tra tự động (L1) sau từng prompt

- **01:** mỗi giá trị trong `bang_chung` phải là chuỗi con của tên hoặc nội dung bước.
- **02:** `bang_chung_1`, `bang_chung_2` phải là chuỗi con. Ghi lại chi tiết khác biệt có nằm trong **phần hiển thị** không (tên + toàn bộ các bước). Nếu không, cặp đó không được dùng để tạo mẫu `tu_choi`, hoặc phải mở rộng phần hiển thị.
- **03 / 04:**
  - các cụm bằng chứng phải là chuỗi con của câu hỏi;
  - regex phủ định loại trừ: `chứ không|không phải|chưa phải|chứ chưa|không thuộc|cũng không`;
  - không có cụm 5 chữ liên tiếp trùng với tên thủ tục;
  - regex số bước `(bước|B)\s*\d`; regex số hiệu văn bản kiểu `\d+/\d{4}/`;
  - độ dài khớp văn phong; trong một lô, 3 chữ mở đầu không trùng nhau;
  - riêng 04: tỉ lệ chữ chung giữa hai câu ≥ 0.8 với loại `thu_tuc`, ≥ 0.6 với loại `buoc`.
- **06:** `ma` phải thuộc danh sách ứng viên; `buoc` không vượt quá số bước. Nếu `cac_dap_an_chap_nhan` chứa từ 2 bước trở lên của cùng một thủ tục, đánh dấu là câu hỏi gộp bước và chuyển cho 07 hoặc người duyệt.
- **07 / 08:** đủ khoá; giá trị `ket_luan` và nhãn xếp hạng hợp lệ.

### 11.6. Chọn bản ngôn ngữ

Chạy 30 đặc tả với cả hai bản trên cùng một app, rồi so sánh:
- tỉ lệ qua L1;
- tỉ lệ được prompt 07 kết luận `nhan`;
- tỉ lệ câu có phủ định loại trừ;
- độ đa dạng (số cụm 3 chữ mở đầu khác nhau).

Chọn một bản cho pipeline chính. Kết quả có thể đưa vào paper như một ablation phụ.

### 11.7. Cần viết thêm

| Prompt / script | Mục đích |
|---|---|
| **09 – thẻ ngữ cảnh thủ tục** | Lớp 1 ở mục 7.2 |
| **10 – danh sách người hỏi và vai trò** | Lớp 2 ở mục 7.3; chạy một lần, người chỉnh sửa |
| **11 – khôi phục khung** | Mục 7.5 và 8.7: điền lại các trường từ câu hỏi; với đoạn chat thêm số lượt, người nói, giá trị cuối cùng |
| **12 – sinh đoạn chat** | Mục 8.6: từ khung ngữ cảnh và kế hoạch phân mảnh |
| **03 – sửa lại** | Nhận khung ngữ cảnh; có chế độ verbalized sampling |
| **04 – thêm loại** | Phản thực cho đoạn chat |
| **Script lấy mẫu khung** | Ràng buộc tương thích, phủ theo cặp, hạn mức, kế hoạch phân mảnh, các chỉ số đa dạng |
| **Script gói prompt** | Điền prompt, xuất lô ra file, đọc JSON trả về, chạy L1, ghi log |

---

## 12. Ba phương án triển khai

| | PA1 – tối thiểu | **PA2 – khuyến nghị cho paper** | PA3 – đầy đủ |
|---|---|---|---|
| Chọn ứng viên | Embedding top-k + lọc 95% + $\mathrm{Eq}$; $K$ cố định theo tầng độ khó | Đồ thị nhầm lẫn + facet + $K$ bằng conformal | PA2 + $\mathrm{conf}$ cập nhật theo model ở mỗi vòng |
| Sinh câu hỏi | Bỏ tên nhiễu khỏi prompt, sửa định nghĩa bước | + khung ngữ cảnh, biến đa dạng, `hoi_lai`, đoạn chat | + contrast set, phản thực |
| Kiểm tra | L1 + 1 chat app giải mù; người duyệt các mẫu bị giải sai | L1–L3 với 2 chat app + Qwen; HITL-1 và HITL-2; tính κ | + Dataset Cartography, 2–3 vòng |
| Công người (ước tính thô) | ~10 giờ | ~25–35 giờ | ~50 giờ trở lên |
| Phù hợp với | Hội nghị trong nước | ACL/EMNLP Findings, LREC-COLING, hội nghị khu vực | Hội nghị chính |

**Điều chỉnh sau khi rà lại luồng:** bắt đầu bằng **phần lõi** ở [mục 4](#4-định-vị-đóng-góp-của-paper), tức PA2 bỏ conformal và đoạn chat, giữ $\mathrm{Eq}$, đồ thị nhầm lẫn, HITL-1, giải mù và HITL-2. Các thành phần còn lại của PA2 và PA3 thêm vào sau, khi phần lõi đã có số liệu.

Cách ước tính cho PA2:
- 3.000 mẫu train, khoảng 30% chuyển người, khoảng 45 giây/mẫu → khoảng 11 giờ.
- 1.500 cặp thủ tục × khoảng 20 giây/cặp → khoảng 8 giờ.
- Phần còn lại cho tập test khoảng 600 mẫu, có hai người cùng duyệt.

Chưa tính thời gian dán prompt (khoảng 630 lượt cho 3.000 câu, xem 9.3).

---

## 13. Thiết kế thí nghiệm cho paper

**Giữ cố định:** Qwen3.5-0.8B với cấu hình LoRA hiện có, cùng số mẫu train, chạy nhiều seed.

**Tập test do người duyệt** gồm:
- thủ tục đã gặp lúc train;
- thủ tục chưa gặp (chia tập theo thủ tục, để đo khả năng tổng quát hoá sang tool mới);
- câu hỏi thật của người dân (chấm theo tập bước chấp nhận được);
- contrast set (khác thủ tục, khác bước, phản thực đoạn chat);
- mẫu không có đáp án, đủ ba kiểu ở [mục 5](#5-phạm-vi-đã-chốt).

**Thứ tự ưu tiên:** RQ1, RQ3, RQ4, RQ5 là phần lõi. RQ2 chỉ chạy khi giữ conformal. RQ-C1 đến RQ-C3 và RQ-chat là phần mở rộng.

**Về câu hỏi thật:** nhiều khả năng người dân ít hỏi theo kiểu xác định được một bước. Vì vậy trên tập này, chỉ số chính là độ chính xác thủ tục và F1 từ chối; độ chính xác bước chỉ báo cáo trên tập con mà người gán nhãn xác định được bước, kèm kích thước tập con đó.

| Câu hỏi nghiên cứu | So sánh | Đo gì |
|---|---|---|
| RQ1 – nguồn nhiễu | ngẫu nhiên / BM25 / embedding top-k / + lọc theo đáp án đúng / đồ thị đầy đủ | Độ chính xác thủ tục, độ chính xác bước, EM cả hai; độ chính xác theo loại nhầm lẫn |
| RQ2 – số ứng viên | $K$ cố định 5 so với $K$ động; test với $K$ = 3, 8, 12 | Độ bền khi $K$ lúc test khác lúc train |
| RQ3 – kiểm tra | không kiểm tra / L1 / L1+L2 / đủ HITL | Precision nhãn (người kiểm), điểm downstream, số phút người cho mỗi mẫu được nhận |
| RQ4 – artifact | prompt thấy nhiễu so với không thấy | Tỉ lệ câu phủ định; điểm trên câu thật so với câu synthetic; điểm trên contrast set |
| RQ5 – từ chối | tỉ lệ `tu_choi` 0/10/20/30%; có/không có `hoi_lai` | F1 từ chối, tỉ lệ từ chối nhầm, độ chính xác khi chọn (đánh đổi kiểu Hammer) |
| RQ-C1 – cách sinh ngữ cảnh | (i) prompt đơn giản như prompt cũ; (ii) + vai và văn phong (kiểu AttrPrompt); (iii) khung đầy đủ + phủ theo cặp + verbalized sampling | Vendi, distinct-n, $\mathrm{Cov}_2$; độ chính xác downstream trên câu hỏi thật |
| RQ-C2 – độ bền | Độ chính xác theo từng trục (phương ngữ, không dấu, chi tiết nhiễu, độ dài) | Mức sụt giảm theo từng trục |
| RQ-C3 – hiểu ngữ cảnh | Cặp đối chứng loại khác bước và khác thủ tục; bỏ chi tiết tiến độ | Độ chính xác trên cặp đối chứng, tỉ lệ chuyển đúng sang `hoi_lai` |
| RQ-chat – hình thức ngữ cảnh | Lời tự kể so với đoạn chat trên cùng khung; số lượt, vị trí chi tiết then chốt, mức phân mảnh, có đính chính, nguồn thông tin, 2 người hay từ 3 người | Độ chính xác theo từng trục; độ chính xác trên cặp phản thực |

- **Baseline:** Qwen zero-shot; top-1 của retriever hoặc reranker (ví dụ bge-reranker-v2-m3); một LLM lớn trên một tập con.
- **Kiểm định thống kê:** khoảng tin cậy bằng bootstrap; McNemar khi so sánh từng cặp model.
- **Báo cáo thêm:** chất lượng dữ liệu (precision nhãn do người kiểm, κ giữa người), chi phí (lượt dán, phút người), các chỉ số ở 9.5.

---

## 14. Việc cần làm tiếp

### 14.1. Ba cổng kiểm tra (làm trước, rẻ, quyết định phần còn lại)

| Cổng | Việc làm | Nếu đạt | Nếu không đạt |
|---|---|---|---|
| **Câu hỏi thật** | Kiểm tra dữ liệu chinhsach.chinhphu.vn: bao nhiêu câu gán được vào một thủ tục trong kho, bao nhiêu câu xác định được bước, bao nhiêu câu có dán chat | Đủ khoảng 300 câu gán được thủ tục → có tập test thật và tập hiệu chỉnh conformal | Tìm nguồn khác (cổng hỏi đáp của bộ, tỉnh). Nếu vẫn thiếu: nhờ người viết câu hỏi (không dùng LLM), ghi rõ trong paper đây không phải câu hỏi thật; bỏ conformal |
| **Ngân sách token** | Đã đo cho $K = 5$ với bước đầy đủ: 1.372–5.399 token, 5/40 mẫu vượt 4096, không mẫu nào vượt 8192. Còn phải làm: nâng `max_length` và kiểm tra bộ nhớ khi huấn luyện; đo với $K$ = 8, 12, có và không có đoạn chat | Huấn luyện được ở `max_length` ≥ 8192 và chọn được $K_{\max}$ đủ lớn hơn 5 → có thể giữ $K$ động | Dùng $K$ cố định theo tầng với $K$ nhỏ hơn; để đoạn chat dài ra ngoài tập train. **Không** quay lại cắt nội dung bước |
| **Sinh lại 32 mẫu** | Sinh lại bằng prompt 03 mới, đo tỉ lệ câu phủ định (hiện 31%); cho một chat app khác giải mù 32 mẫu cũ và mới bằng prompt 06 | Tỉ lệ phủ định giảm rõ → có số liệu đầu tiên cho RQ4, sinh quy mô lớn được | Sửa prompt 03 rồi thử lại, chưa sinh quy mô lớn |

Các ngưỡng trong bảng là gợi ý, chốt lại khi có số đo.

### 14.2. Sau khi qua cổng (phần lõi)

1. **Thử bản Việt và bản Anh** của prompt 03 trên 30 đặc tả, chọn bản cho pipeline chính.
2. **Xây $\mathrm{Eq}$, facet và kNN cho toàn kho thủ tục.** Xuất 200 cặp có điểm nhầm lẫn cao nhất để tự duyệt thử, ước lượng có bao nhiêu cặp thực ra trùng nhau.
3. **Nâng `max_length`** trong `configs/pilot_lora.yaml` lên ít nhất 8192, huấn luyện lại pilot trên bản bước đầy đủ và so với bản cắt 150 ký tự (lưu ở `ban_cat_150/`).
4. **Sinh lại câu hỏi rồi dựng lại bộ pilot bằng script mới** (script đã sửa xong, xem [2.1](#21-script-dựng-dữ-liệu-sau-khi-sửa-10122026)). Câu hỏi cũ bị L1 loại 21/40 nên cần câu hỏi sinh bằng prompt 03 trước. Thay hai chỗ dùng tạm (BM25, láng giềng theo tên) khi có retriever và đồ thị S1.
5. **Sửa prompt 03** để nhận khung ngữ cảnh tối giản; viết script gói prompt.
6. **Gắn cờ thủ tục có thể đã lỗi thời** do bỏ cấp huyện; kiểm tra ngày hiệu lực của dữ liệu DVC.
7. **Đọc điều khoản sử dụng** của từng chat app về việc dùng output để huấn luyện và công bố dataset.

### 14.3. Phần mở rộng

- Viết prompt 09–12 (cả hai bản), thêm loại phản thực cho prompt 04, viết script lấy mẫu khung đầy đủ (phủ theo cặp, kế hoạch phân mảnh).
- Conformal cho $K$, đoạn chat, các phương án nhiều LLM còn lại, vòng lặp S6.

---

## 15. Câu hỏi còn mở

- **Người B trong đoạn chat có bao giờ là chính chatbot không?** Nếu có, đó là lịch sử nhiều lượt, ngoài phạm vi hiện tại.
- **Quy ước cho câu hỏi gộp bước:** đang áp dụng mặc định (train: một bước; test câu thật: tập bước chấp nhận). Phương án khác: nhãn là bước sớm nhất cho cả dữ liệu train.
- **Dùng system prompt 00a hay 00b** (có hay không có `hoi_lai`).
- **Dùng prompt bản Việt hay bản Anh** cho pipeline chính.
- **Tỉ lệ lời tự kể / đoạn chat** và tỉ lệ `tu_choi`: chỉnh theo dữ liệu thật nếu có.
- **Có giữ $K$ bằng conformal không:** tuỳ kết quả cổng token và cổng câu hỏi thật ở [14.1](#141-ba-cổng-kiểm-tra-làm-trước-rẻ-quyết-định-phần-còn-lại).
- **`max_length` bao nhiêu:** 8192 đủ cho 5 ứng viên đầy đủ; cần nhiều hơn nếu tăng $K$ hoặc thêm đoạn chat. Phụ thuộc bộ nhớ GPU khi huấn luyện, chưa thử.

---

## 16. Tài liệu tham khảo

**Function calling và tool use**
- [APIGen](https://arxiv.org/pdf/2406.18518) · [APIGen-MT (NeurIPS 2025)](https://arxiv.org/abs/2504.03601)
- [ToolACE (ICLR 2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/663865ea167425c6c562cb0b6bcf76c7-Abstract-Conference.html)
- [Hammer (ICLR 2025)](https://arxiv.org/pdf/2410.04587)
- [When2Call (NAACL 2025)](https://aclanthology.org/2025.naacl-long.174)
- [ToolFlow (NAACL 2025)](https://aclanthology.org/2025.naacl-long.214)
- [ToolRet (Findings ACL 2025)](https://aclanthology.org/2025.findings-acl.1258)
- [BFCL](https://gorilla.cs.berkeley.edu/blogs/12_bfcl_v2_live.html)

**Nhiễu khó và truy xuất**
- [NV-Retriever](https://arxiv.org/abs/2407.15831) · [SimANS (EMNLP 2022)](https://aclanthology.org/2022.emnlp-industry.56) · [RocketQA](https://arxiv.org/abs/2010.08191) · [ANCE](https://arxiv.org/abs/2007.00808)
- [RankGPT](https://arxiv.org/abs/2304.09542) · RRF (Cormack et al., SIGIR 2009)

**Kiểm tra dữ liệu sinh và phối hợp người – LLM**
- [Promptagator](https://arxiv.org/pdf/2209.11755) · [Alberti et al. 2019 – Roundtrip Consistency](https://arxiv.org/abs/1906.05416)
- [CoAnnotating](https://arxiv.org/pdf/2310.15638) · [MEGAnno+](https://arxiv.org/html/2402.18050v1) · [HyPAC](https://arxiv.org/html/2602.02550v1)
- [Survey: LLM-driven synthetic data](https://arxiv.org/pdf/2406.15126)
- [Hypothesis-only biases trong NLI do LLM sinh](https://arxiv.org/pdf/2410.08996)
- [Contrast Sets](https://arxiv.org/abs/2004.02709) · [ANLI](https://arxiv.org/abs/1910.14599) · [Dataset Cartography](https://arxiv.org/abs/2009.10795)
- [Conformal prediction – Angelopoulos & Bates](https://arxiv.org/abs/2107.07511) · [MiCP – conformal cho RAG nhiều lượt](https://arxiv.org/html/2604.01413v1)

**Nhiều LLM: hội đồng, gộp nhãn, chấm, xếp hạng**
- [PoLL – Replacing Judges with Juries](https://arxiv.org/abs/2404.18796) · [Great Models Think Alike (ICML 2025)](https://arxiv.org/abs/2502.04313) · [Panickssery et al. 2024 – self-preference](https://arxiv.org/abs/2404.13076)
- [Gộp nhãn có tính phụ thuộc cho LLM-as-a-Judge](https://arxiv.org/html/2601.22336v1) · [Aggregating Crowd of LLMs (EACL 2026)](https://aclanthology.org/2026.findings-eacl.125) · [LMCrowd (COLING 2025)](https://aclanthology.org/2025.coling-main.748.pdf) · [Dawid–Skene/GLAD với crowd-kit](https://arxiv.org/pdf/2601.02370)
- [Multilingual Arbitrage (ACL 2025)](https://arxiv.org/html/2408.14960v1) · [CrowdSelect](https://arxiv.org/html/2503.01836v1) · [Polyglot Teachers](https://arxiv.org/html/2604.11290)
- [Mixture-of-Agents](https://arxiv.org/abs/2406.04692) · [LLM-Blender](https://arxiv.org/abs/2306.02561) · [ChatEval](https://arxiv.org/abs/2308.07201) · [Multiagent Debate](https://arxiv.org/abs/2305.14325)
- [CheckEval](https://arxiv.org/abs/2403.18771) · [TICK](https://arxiv.org/html/2410.03608v1)
- [Thiên lệch vị trí ở LLM-as-a-Judge](https://arxiv.org/html/2406.07791v9) · [AACL 2026 về đảo thứ tự](https://aclanthology.org/2026.aacl-long.207.pdf) · [Arena Learning](https://arxiv.org/abs/2407.10627)

**Sinh ngữ cảnh và đa dạng**
- [Schema-Guided Dialogue](https://arxiv.org/pdf/1909.05855v2.pdf) · [M2M – Dialogue Self-Play](https://arxiv.org/html/1801.04871) · [SODA (EMNLP 2023)](https://aclanthology.org/2023.emnlp-main.799)
- [AttrPrompt (NeurIPS 2023)](https://arxiv.org/abs/2306.15895) · [Persona Hub](https://arxiv.org/html/2406.20094v1) · [LLM làm phẳng nhóm người (Wang et al.)](https://arxiv.org/abs/2402.01908)
- [Verbalized Sampling (ICML 2026)](https://arxiv.org/abs/2510.01171)
- [On the Diversity of Synthetic Data (Chen et al.)](https://arxiv.org/abs/2410.15226) · [Prismatic Synthesis / G-Vendi](https://arxiv.org/pdf/2505.20161) · [MetaSynth](https://arxiv.org/pdf/2504.12563) · [Survey: Quality, Diversity, Complexity](https://arxiv.org/pdf/2412.02980) · [Adaptive Coverage](https://arxiv.org/html/2504.14508v1)
- [Combinatorial testing cho LLM (ICTSS 2023)](https://doi.org/10.1007/978-3-031-43240-8_16)
- Shi et al., *Large Language Models Can Be Easily Distracted by Irrelevant Context* (ICML 2023)
- QAGS (Wang et al., ACL 2020) · QuestEval (Scialom et al., EMNLP 2021)

**Ngữ cảnh dạng hội thoại**
- [LLMs Get Lost In Multi-Turn Conversation (Laban et al.)](https://arxiv.org/abs/2505.06120v1) · [Intent Mismatch… (Liu et al., 2026)](https://arxiv.org/html/2602.07338v1)
- [DIALOGIC (Findings EMNLP 2022)](https://aclanthology.org/2022.findings-emnlp.318) · [CoCo (ICLR 2021)](https://arxiv.org/abs/2010.12850)
- [Molweni](https://arxiv.org/pdf/2004.05080) · [SAMSum](https://arxiv.org/abs/1911.12237) · [Lost in the Middle](https://arxiv.org/abs/2307.03172)

**Tiếng Việt và bối cảnh hành chính**
- [QA cho dịch vụ hành chính công (SoICT)](https://users.soict.hust.edu.vn/huonglt/Question_Answering_System_for_Vietnamese_Public_Administrative_Services.pdf) · [VietPSLM](https://www.springerprofessional.de/en/a-small-language-model-and-domain-specific-resources-for-vietnam/51764502) · [VLQA](https://arxiv.org/html/2507.19995v1)
- Chính quyền hai cấp, 34 tỉnh thành từ 1/7/2025: [Báo Chính phủ](https://en.baochinhphu.vn/historic-milestone-in-modern-viet-nam-111250701123506887.htm) · [Nhân Dân](https://special.nhandan.vn/chinh-quyen-dia-phuong-2-cap-bai1/index.html)
