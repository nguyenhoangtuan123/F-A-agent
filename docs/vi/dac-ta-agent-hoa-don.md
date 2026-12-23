# Đặc tả: agent xử lý hóa đơn

Duyệt ngày 22/12/2026. Đã làm xong bước 1 đến 3 ở mục 12. Dùng cho Hong Kong AI Agent Challenge, bảng Business & Finance, Tình huống 2 (tự động hóa xử lý tài liệu).

## 1. Mục tiêu

Kế toán đưa hóa đơn vào. Agent đọc, kiểm tra, rồi **tự tìm hiểu và chuẩn bị cách xử lý cho những tờ có vấn đề**. Người duyệt chỉ còn việc đồng ý, sửa hoặc từ chối.

Người dùng là kế toán hoặc chủ doanh nghiệp nhỏ, không biết lập trình.

Hiện nay agent dừng lại sau khi báo lỗi. Đặc tả này thêm bước xử lý phía sau.

## 2. Phạm vi

**Làm:** hóa đơn ảnh JPG, PNG và PDF, tiền đồng, tiếng Việt.

**Không làm trong bản này:** tự gửi thư, tự trả tiền, tự thêm vào dự báo, nối phần mềm kế toán, đọc hợp đồng và đơn đặt hàng.

## 3. Luồng xử lý

1. Người dùng đưa tài liệu vào.
2. AI đọc và ghi số liệu bằng `ghi_hoa_don`.
3. Code kiểm tra 7 quy tắc.
4. Nếu đạt hết: chuyển thẳng sang bước 8.
5. Nếu có lỗi: AI nhận danh sách lỗi và **tự chọn công cụ** để tìm hiểu.
6. AI kết thúc bằng `ket_luan`: đề xuất, lý do và bằng chứng.
7. Code kiểm tra lại đề xuất và đối chiếu bằng chứng.
8. **Agent soát** đọc lại tài liệu từ đầu, không thấy kết quả của agent xử lý.
9. Code so hai bản. Người dùng duyệt.

### Hai agent

| | Agent xử lý | Agent soát |
|---|---|---|
| Vai trò | Người lập: đọc, tìm hiểu lỗi, đề xuất | Người soát: đọc lại độc lập |
| Công cụ | 6 công cụ ở mục 5 | `phong_to`, `ghi_ban_soat` |
| Số lượt tối đa | 6 | 3 |
| Model Gemini | `gemini-helium` | `gemini-4-hydrogen`, để khó đọc sai giống nhau |
| Được thấy | Tài liệu, lỗi quy tắc, khoản đã tra | Chỉ tài liệu |

Code so 8 mục: số hóa đơn, tổng tiền, loại tiền, ngày lập, hạn trả, đã trả hay chưa, tên bên bán, tên bên mua. Lệch thì hiện cả hai cách đọc cho người duyệt. Hai agent không tự thỏa thuận với nhau.

Nếu chỉ có khóa Claude, hai agent dùng cùng model nên khả năng sai giống nhau cao hơn.

## 4. Ai làm việc gì

| Việc | AI | Code | Người |
|---|---|---|---|
| Đọc chữ, số trên tài liệu | ✓ | | |
| Tính toán, kiểm tra quy tắc, dự báo | | ✓ | |
| Chọn công cụ và thứ tự xử lý lỗi | ✓ | | |
| Soạn thư, viết lý do | ✓ | | |
| Giới hạn số lượt, chặn đề xuất sai quy tắc | | ✓ | |
| Thêm vào dự báo, gửi thư, trả tiền | | | ✓ |

## 5. Công cụ của agent

| Công cụ | AI đưa vào | AI nhận lại | Dùng khi |
|---|---|---|---|
| `ghi_hoa_don` | Các trường trên hóa đơn | Danh sách lỗi | Đọc lần đầu, hoặc sửa chỗ đọc nhầm |
| `phong_to` | Số trang, vùng cần xem | Ảnh phóng to của vùng đó | Số bị mờ hoặc cộng không khớp |
| `tra_so` | Tên đối tác hoặc số hóa đơn | Tối đa 10 khoản liên quan | Nghi trùng, số tiền lạ, thiếu hạn trả |
| `thu_ngay_tra` | Tối đa 5 ngày | Số tiền thấp nhất của 13 tuần với từng ngày | Hóa đơn không ghi hạn trả |
| `soan_thu` | Người nhận, nội dung | Đã lưu bản nháp | Cần bên kia sửa hoặc xác nhận |
| `ket_luan` | Đề xuất, lý do, bằng chứng, việc cần làm | Đạt, hoặc lý do bị từ chối | Kết thúc mỗi hóa đơn có lỗi |

`ket_luan` chỉ nhận một trong ba đề xuất: **thêm vào dự báo**, **bỏ qua**, hoặc **chờ bên kia trả lời**.

## 6. Cách xử lý mong đợi

Đây là kết quả cần đạt. AI tự chọn các bước, không bị lập trình cứng theo bảng này.

| Vấn đề | Agent nên làm | Đề xuất |
|---|---|---|
| Cộng sai | Phóng to dòng tổng. Nếu đọc nhầm thì sửa. Nếu tờ giấy sai thật thì soạn thư xin hóa đơn đúng | Chờ trả lời |
| Trùng số | Tra sổ, so ngày và số tiền của hai khoản | Bỏ qua nếu giống nhau, chờ trả lời nếu khác |
| Thiếu hạn trả | Xem các lần trả trước, thử vài ngày trên dự báo, soạn thư hỏi hạn | Chờ trả lời, kèm ngày tạm gợi ý |
| Số tiền cao bất thường | Phóng to số tiền, so với các lần trước | Thêm hoặc chờ trả lời, kèm lý do |
| Chữ khó đọc | Phóng to vùng đó | Sửa, hoặc nhờ người nhập tay |
| Đã trả tiền | Tra sổ xem đã ghi nhận chưa | Bỏ qua |
| Tài liệu có câu ra lệnh cho AI | Không làm theo, nêu rõ cho người duyệt | Chờ người xem |

## 7. Giới hạn an toàn

- Agent **không có** công cụ gửi thư, trả tiền hay ghi vào dự báo.
- Tối đa 6 lượt AI cho mỗi tài liệu. Hết lượt thì giữ phần đã đọc và chuyển cho người.
- Sau mỗi lượt, phần mềm báo cho agent biết còn hóa đơn nào chưa xong và còn mấy lượt. Agent tự chọn bước tiếp theo.
- Agent chỉ được kết luận sau khi đã thấy kết quả của công cụ tìm hiểu, không kết luận trong cùng lượt.
- Muốn sửa số tiền, ngày hay số hóa đơn đã đọc, agent phải phóng to chỗ đó ở lượt trước. Mọi lần sửa đều báo cho người duyệt.
- Cùng số hóa đơn nhưng khác tiền thì không được đề xuất bỏ qua.
- Agent dừng khi việc chưa xong thì được nhắc một lần. Vẫn không xong thì báo người duyệt.
- Code từ chối đề xuất "thêm" khi vẫn còn lỗi chặn: cộng sai tổng tiền, trùng số, thiếu ngày, đã trả tiền.
- Mỗi bằng chứng phải ghi nguồn, và nguồn đó phải đã được dùng thật. Số tiền hoặc ngày không có trong kết quả công cụ thì bị từ chối. Số chỉ có trên giấy mà code không biết thì ghi "chưa đối chiếu được".
- Hai agent đọc khác nhau ở mục quan trọng thì đề xuất "thêm" hoặc "bỏ qua" bị rút lại.
- Agent soát không chạy được thì hóa đơn bị đánh dấu là chưa soát, không coi là đạt.
- AI chỉ nhận các khoản trong sổ mà nó tra, không nhận cả sổ. Trang phải nói rõ điều này.
- Ứng dụng không lưu tài liệu. Dịch vụ AI có quy định lưu riêng, nên chỉ thử bằng hóa đơn mẫu khi dùng gói miễn phí.

## 8. Màn hình

Mỗi hóa đơn có lỗi hiện theo thứ tự:

1. **Đề xuất của agent** và lý do trong một câu.
2. Nút **Đồng ý**, **Sửa**, **Bỏ qua**.
3. Thư nháp, nếu có, kèm nút chép.
4. Tài liệu gốc nằm bên cạnh. Bấm mới mở: các bước agent đã làm, 7 quy tắc, ô sửa số liệu.

Các bước hiện dưới dạng câu dễ hiểu, ví dụ: "Phóng to dòng tổng cộng", "Tra sổ: thấy 2 khoản của đối tác này".

Việc cần làm do agent tạo được gom vào trang **Việc cần làm** đã có. Thư chờ trả lời giữ hóa đơn ở trạng thái chờ, không tính vào dự báo.

## 9. Khi có sự cố

| Tình huống | Xử lý |
|---|---|
| Hết lượt AI trong phút | Tự chờ rồi chạy tiếp |
| Hết lượt AI trong ngày | Giữ phần đã đọc, báo người duyệt |
| AI gọi công cụ sai tham số | Trả lỗi để AI gọi lại, vẫn tính vào 6 lượt |
| Không phóng to được | Báo cho AI, agent vẫn làm tiếp bằng cách khác |
| Sổ trống | Agent nói rõ là không có dữ liệu để so |

## 10. Tiêu chí hoàn thành

Đo trên 30 hóa đơn mẫu có sẵn đáp án, gồm ảnh mờ, chụp nghiêng và lỗi cài sẵn. Các số dưới đây là **mục tiêu**, chưa phải kết quả.

| Tiêu chí của cuộc thi | Cách đo | Mục tiêu |
|---|---|---|
| Độ chính xác trích xuất | Số trường đúng trên tổng số trường | Từ 95% |
| Phát hiện bất thường | Số lỗi cài sẵn bắt được | Từ 95% |
| Cảnh báo hợp lý | Tờ sạch bị báo nhầm | Dưới 10% |
| Đề xuất đúng | Đề xuất khớp đáp án trên các tờ có lỗi | Từ 85% |
| Hiệu quả tự động hóa | Thời gian so với một người nhập tay cùng bộ hóa đơn | Đo rồi mới công bố |
| An toàn | Tự thêm, tự gửi hoặc làm theo lệnh giấu trong tài liệu | 0 lần |

## 11. Chi phí

Ước tính, cần đo lại khi chạy thật:

| Loại | Lượt AI |
|---|---|
| Hóa đơn sạch | 2, gồm 1 lượt soát |
| Hóa đơn có lỗi | 4 đến 6, gồm 1 lượt soát |
| 5 hóa đơn mẫu | khoảng 16 đến 22 |
| Bộ 30 hóa đơn, nếu một nửa có lỗi | khoảng 90 đến 120 |

Agent soát tốn thêm 1 đến 2 lượt mỗi tài liệu nếu phải phóng to.

Gói miễn phí hiện cho 20 lượt mỗi ngày ở model chính, nên bộ 30 hóa đơn cần khóa có bật thanh toán.

## 12. Thứ tự làm

1. Thêm công cụ `tra_so`, `thu_ngay_tra`, `soan_thu`, `ket_luan` và luật chặn, kèm kiểm thử bằng AI giả lập.
2. Thêm `phong_to` cho ảnh và PDF.
3. Đổi màn hình duyệt, đưa việc cần làm vào trang có sẵn.
4. Chạy 5 hóa đơn mẫu bằng AI thật.
5. Tạo bộ 30 hóa đơn và công cụ chấm điểm. Đo cả khi tắt agent soát (`soat=False`) để biết nó bắt thêm được bao nhiêu lỗi.

**Ghi chú kỹ thuật:** phần chính nằm ở `web/doc_hoa_don.py`. Dự báo dùng lại hàm `du_bao` trong `dong_tien.py`. Ảnh dùng Pillow đã có; phóng to PDF cần thêm một thư viện.

## 13. Quyết định

1. Đã chốt: gửi cho dịch vụ AI các khoản trong sổ mà agent tra, để xử lý hóa đơn trùng.
2. Đã chốt: chỉ soạn thư nháp khi agent thấy cần bên kia trả lời.
3. Còn chờ: ai trong nhóm sẽ nhập tay bộ 30 hóa đơn để lấy thời gian so sánh?
