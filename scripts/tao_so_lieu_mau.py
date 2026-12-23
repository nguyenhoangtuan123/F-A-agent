"""Tạo file Excel mẫu (công ty và số liệu hư cấu) để thử nút "Dùng số liệu của tôi"."""
import sys
from datetime import date, timedelta
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
from dong_tien import ghi_excel  # noqa: E402

T0 = date(2026, 12, 21)
# (tuần, thứ từ 0, loại, đối tác, chứng từ, triệu đồng, đã trả, nhóm chi, hoãn được, số ngày hay trễ)
# XM-31 trùng với hóa đơn mẫu số 3 để thử agent.
DONG = [
    (-3, 1, "Thu", "Công ty Xây dựng Trường Phát", "BH-201", 260, 60, "", "", 21), (1, 3, "Thu", "Đại lý Phú Quý", "BH-214", 190, 0, "", "", 0),
    (1, 4, "Chi", "Tiền điện, nước, internet", "DV-12", 28, 0, "Vận hành", "Không", 0), (2, 1, "Chi", "Xi măng Hoàng Long", "XM-31", 350, 0, "Nhập hàng", "Không", 0),
    (2, 3, "Chi", "Lương tháng 12", "L-12", 235, 0, "Lương", "Không", 0), (3, 0, "Chi", "Thuê kho tháng 1", "TK-01", 55, 0, "Vận hành", "Không", 0),
    (3, 2, "Thu", "Nhà thầu Đông Dương", "BH-219", 410, 0, "", "", 10), (4, 1, "Chi", "Gạch ốp lát Tân Phú", "GL-08", 390, 0, "Nhập hàng", "Có", 0),
    (4, 4, "Thu", "Cửa hàng Hải Yến", "BH-222", 175, 0, "", "", 5), (5, 2, "Chi", "Thuế GTGT quý 4", "T-Q4", 145, 0, "Thuế, bảo hiểm", "Không", 0),
    (6, 1, "Chi", "Lương và thưởng Tết", "L-01", 420, 0, "Lương", "Không", 0), (6, 3, "Chi", "Trả góp xe tải", "V-03", 38, 0, "Trả nợ vay", "Không", 0),
    (7, 2, "Thu", "Công ty Xây dựng Trường Phát", "BH-228", 520, 0, "", "", 21), (8, 0, "Chi", "Thuê kho tháng 2", "TK-02", 55, 0, "Vận hành", "Không", 0),
    (9, 1, "Thu", "Nhà thầu Đông Dương", "BH-233", 360, 0, "", "", 10), (10, 2, "Chi", "Sơn và phụ gia Minh Khang", "SN-17", 210, 0, "Nhập hàng", "Có", 0),
    (11, 0, "Chi", "Lương tháng 2", "L-02", 235, 0, "Lương", "Không", 0), (12, 1, "Thu", "Đại lý Phú Quý", "BH-240", 280, 0, "", "", 0),
    (13, 2, "Chi", "Thuê kho tháng 3", "TK-03", 55, 0, "Vận hành", "Không", 0),
]
COT = ("Ngày dự kiến", "Loại", "Đối tác / nội dung", "Chứng từ / đợt", "Giá trị đợt", "Đã thanh toán", "Nhóm chi", "Hoãn được?", "Khách thường trễ (ngày)")

if __name__ == "__main__":
    dong = [dict(zip(COT, (T0 + timedelta(days=(t - 1) * 7 + n), *con))) | {"Nguồn đối chiếu": "Số liệu mẫu"} for t, n, *con in DONG]
    ra = GOC / "web" / "mau" / "so-lieu-mau.xlsx"
    ra.write_bytes(ghi_excel({"bat_dau": T0, "tong_tien": 1250, "han_che": 50, "du_phong": 300}, dong))
    print(ra, len(dong))
