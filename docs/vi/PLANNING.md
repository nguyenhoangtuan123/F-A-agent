# Lập kế hoạch tài chính

Các trang kế hoạch dùng để lập ngân sách, cập nhật dự báo, so sánh kịch bản, dự báo dòng tiền và duyệt phiên bản. Mọi phép tính chạy trên máy, không cần API key.

## Tạo kế hoạch

Mở **Kế hoạch → Tạo hoặc nhập kế hoạch** và chọn một cách:

- **Kế hoạch mẫu:** 24 tháng từ 01/2026 đến 12/2027, số thực tế đã khóa đến 06/2026.
- **Ngân sách trống:** tạo phòng ban và tài khoản đầu tiên, rồi thêm phần còn lại ở trang Ngân sách. Nếu chỉ lập kế hoạch tương lai, chọn 0 tháng đã khóa.
- **File kế hoạch CSV / XLSX:** nhập bảng theo mẫu ở cuối trang.
- **Sổ chi phí đang mở:** dùng sổ ở trang Báo cáo; mỗi tài khoản cần đủ 12 tháng ngân sách.
- **Khôi phục bản sao lưu:** tạo bản nháp mới từ file JSON, không ghi đè kế hoạch cũ.

## Ngân sách

Lọc theo phòng ban và tài khoản, chọn Ngân sách hoặc Dự báo, sửa bảng rồi lưu kèm lý do. Số thực tế không sửa được ở đây.

- **Thêm tài khoản:** chọn phân loại Doanh thu, Giá vốn, Lương, Chi phí hoạt động hoặc Khấu hao. Doanh thu và chi phí đều nhập số dương.
- **Phân bổ ngân sách năm:** nhập 12 tỷ trọng, cách nhau bằng dấu phẩy. Tổng các tháng luôn khớp mục tiêu năm.

Bản dự báo và kịch bản khóa ngân sách gốc. Bản đã duyệt khóa hoàn toàn.

## Cập nhật số thực tế

Ở trang Ngân sách, mở **Cập nhật số thực tế và khóa kỳ**, tải file mẫu, điền các tháng đã khóa và để trống phần còn lại. Ô trống được bỏ qua, không tính là 0. Dòng lạ, dòng trùng hoặc số sau ngày khóa sẽ bị từ chối.

Sau khi khóa thêm kỳ, hãy xác nhận lại số dư đầu kỳ ở trang Dòng tiền. Nếu chưa làm, bạn không gửi duyệt được.

## Dự báo và kịch bản

| Phương pháp | Cách tính | Cần có |
| --- | --- | --- |
| Ngân sách | Lấy ngân sách của từng tháng | Ngân sách mọi dòng |
| Theo tháng thực tế gần nhất | Lặp lại tháng đã khóa gần nhất | Tháng gần nhất đầy đủ |
| Trung bình 3 tháng gần nhất | Trung bình ba tháng đã khóa | Ba tháng đầy đủ |

Tạo dự báo sẽ thay toàn bộ dự báo tương lai; hãy áp dụng lại lịch nhân sự và đầu tư nếu cần. Để thử phương án khác, tạo **Kịch bản** ở trang Duyệt kế hoạch rồi xem trước thay đổi.

Hai phiên bản chỉ so sánh được khi cùng đồng tiền và cùng phòng ban, tài khoản, phân loại. Chỉ các tháng chung được so sánh.

## Yếu tố kinh doanh

- **Doanh thu:** số lượng × giá × (1 + tăng trưởng tháng) lũy kế theo tháng.
- **Nhân sự:** số người × lương tháng × (1 + tỷ lệ phúc lợi), tăng lương vào mỗi dịp tròn năm.
- **Đầu tư:** khấu hao đều từ tháng đưa vào sử dụng; tiền trả đủ trong tháng đó.

Lịch nhân sự và đầu tư **thay thế** dự báo của tài khoản tương ứng, nên hãy nhập đủ toàn bộ nhân sự hoặc tài sản của tài khoản đó.

## Dòng tiền

Nhập tiền, phải thu và phải trả ngay sau kỳ khóa, cùng độ trễ thu và trả từ 0 đến 3 tháng. Lương trả trong tháng; khấu hao không tính vào tiền. Ứng dụng chỉ ra tháng đầu tiên âm tiền.

Thuế, trả nợ và các khoản khác phải tự nhập. Ứng dụng không tính VAT, tồn kho hay bảng cân đối kế toán.

## Hỏi trợ lý về kế hoạch

| Câu hỏi | Kết quả |
| --- | --- |
| `tóm tắt kế hoạch` | Ngân sách và ước tính theo tháng |
| `ngân sách phòng Sales năm 2026` | Ngân sách của phòng trong năm |
| `còn năm 2027 thì sao?` | Cùng báo cáo cho năm mới |
| `dự báo quý 3/2026` | Các tháng dự báo trong quý |
| `dòng tiền năm 2027` | Dòng tiền trong năm |
| `chênh lệch lớn nhất` | Tối đa 10 chênh lệch bất lợi |
| `nếu tăng ngân sách Marketing 8% trong tháng 10/2026 thì sao?` | Xem trước ảnh hưởng, chưa lưu |
| `giảm chi phí Marketing 5% trong tháng 10/2026` | Đề xuất đổi dự báo |
| `xuất ra Excel` | File Excel của kết quả vừa rồi |

Thay đổi **ngân sách** chỉ đổi mục tiêu. Câu trả lời cũng minh họa riêng ảnh hưởng nếu thật sự chi thêm. Muốn đổi mức chi dự kiến, hãy hỏi về **dự báo**. Nếu không nêu, trợ lý hiểu là dự báo và áp dụng cho mọi tháng còn mở; cả hai điều này đều được ghi trong câu trả lời.

“Tháng sau” tính theo ngày trên máy. Các tháng đã khóa không thay đổi được. Hãy xem **Các tháng bị ảnh hưởng** rồi chọn **Áp dụng thay đổi** hoặc **Bỏ đề xuất**.

## Duyệt, lưu và xuất file

Kế hoạch đi qua **Nháp → Đã gửi duyệt → Đã duyệt**. Bản đã gửi có thể trả về nháp. Mỗi lần lưu đều giữ lại một phiên bản kèm thời gian, tên người thực hiện và lý do.

Đây là quy trình trên máy: tên người duyệt chỉ là nhãn, không phải tài khoản có xác thực. Dữ liệu nằm trong `data/planning.sqlite3`. Hãy tải bản sao lưu JSON hoặc sao chép file này thường xuyên.

## Mẫu file kế hoạch

| Cột | Tên tiếng Việt | Ý nghĩa |
| --- | --- | --- |
| `period` | Kỳ | Tháng dạng `YYYY-MM` |
| `department` | Phòng ban | Không để trống |
| `account` | Tài khoản | Không để trống |
| `category` | Phân loại | `Revenue`, `COGS`, `Payroll`, `Opex` hoặc `Depreciation` |
| `budget` | Ngân sách | Số tiền mỗi tháng |
| `actual` | Thực tế | Để trống nếu chưa có |
| `forecast` | Dự báo | Số tiền mỗi tháng |
| `currency` | Tiền tệ | Tùy chọn, phải khớp kế hoạch |

Mỗi phòng ban/tài khoản cần đúng một dòng cho mỗi tháng. Giới hạn 20 MB và 50.000 dòng. Giá trị trong cột phân loại phải giữ tiếng Anh.
