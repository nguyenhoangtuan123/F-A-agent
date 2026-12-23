"""Tạo các file thử nạp với cách trình bày khác nhau (công ty và số liệu hư cấu)."""
import csv
import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl
from PIL import Image, ImageDraw, ImageFont

RA = Path(__file__).resolve().parents[1] / "web" / "mau" / "thu-nap"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def word(ten: str, doan: list[str], bang: list[list[str]] = ()) -> None:
    p = lambda t: f"<w:p><w:r><w:t xml:space='preserve'>{escape(t)}</w:t></w:r></w:p>"  # noqa: E731
    vien = "".join(f"<w:{c} w:val='single' w:sz='4'/>" for c in ("top", "left", "bottom", "right", "insideH", "insideV"))
    tbl = f"<w:tbl><w:tblPr><w:tblBorders>{vien}</w:tblBorders></w:tblPr>" + "".join("<w:tr>" + "".join(f"<w:tc>{p(o)}</w:tc>" for o in d) + "</w:tr>" for d in bang) + "</w:tbl>" if bang else ""
    with zipfile.ZipFile(RA / ten, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'><Default Extension='rels' ContentType='application/vnd.openxmlformats-package.relationships+xml'/><Default Extension='xml' ContentType='application/xml'/><Override PartName='/word/document.xml' ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml'/></Types>")
        z.writestr("_rels/.rels", "<Relationships xmlns='http://schemas.openxmlformats.org/package/2006/relationships'><Relationship Id='r1' Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument' Target='word/document.xml'/></Relationships>")
        z.writestr("word/document.xml", f"<w:document xmlns:w='{W}'><w:body>{''.join(map(p, doan))}{tbl}{p('')}</w:body></w:document>")


def excel(ten: str, trang: dict[str, list[list]]) -> None:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for t, dong in trang.items():
        ws = wb.create_sheet(t)
        for d in dong:
            ws.append(d)
        for c in "ABCDEFGH":
            ws.column_dimensions[c].width = 22
        for o in (o for d in ws.iter_rows() for o in d):
            o.number_format = "dd/mm/yyyy" if isinstance(o.value, date) else "#,##0" if isinstance(o.value, (int, float)) and o.value > 999 else "General"
    wb.save(RA / ten)


def main() -> None:
    RA.mkdir(parents=True, exist_ok=True)
    excel("1-cong-no-phai-thu.xlsx", {"Tổng hợp": [
        ["CÔNG TY TNHH VẬT LIỆU AN BÌNH"], ["BẢNG THEO DÕI CÔNG NỢ PHẢI THU"], ["Đến ngày 21/12/2026"], [],
        ["STT", "Mã KH", "Tên khách hàng", "Số HĐ", "Ngày hóa đơn", "Hạn thanh toán", "Tổng tiền", "Đã thanh toán", "Còn lại"],
        [1, "KH01", "Công ty Xây dựng Trường Phát", "BH-301", date(2026, 11, 20), date(2026, 12, 20), 260_000_000, 60_000_000, 200_000_000],
        [2, "KH07", "Đại lý Phú Quý", "BH-314", date(2026, 12, 2), date(2027, 1, 8), 185_500_000, 0, 185_500_000],
        [3, "KH03", "Nhà thầu Đông Dương", "BH-319", date(2026, 12, 10), None, 410_000_000, 0, 410_000_000],
        [4, "KH09", "Cửa hàng Hải Yến", "BH-322", date(2026, 12, 12), date(2027, 1, 22), 75_000_000, 75_000_000, 0],
        [None, None, "Tổng cộng", None, None, None, 930_500_000, 135_000_000, 795_500_000]]})
    with (RA / "2-so-thu-chi.csv").open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, delimiter=";").writerows([
            ["Sổ thu chi dự kiến (triệu đồng)"], ["Ngày", "Diễn giải", "Thu", "Chi"], ["05/01/2027", "Thu tiền đại lý Phú Quý", "190", ""], ["08/01/2027", "Trả lương tháng 12", "", "235"],
            ["12/01/2027", "Tiền điện, nước", "", "28,5"], ["19/01/2027", "Nhà thầu Đông Dương trả đợt 2", "410", ""], ["25/01/2027", "Đóng thuế GTGT", "", "145"], ["Cộng", "", "600", "408,5"]])
    word("3-no-nha-cung-cap.docx", ["Danh sách nợ nhà cung cấp cần trả đầu năm 2027"], [
        ["Nhà cung cấp", "Số hóa đơn", "Ngày đến hạn", "Số tiền"], ["Xi măng Hoàng Long", "XM-41", "14/01/2027", "350.000.000 đ"],
        ["Gạch ốp lát Tân Phú", "GL-18", "28/01/2027", "192.750.000 đ"], ["Sơn Minh Khang", "SN-27", "đầu tháng 2", "88 triệu"]])
    word("4-ghi-chu.docx", ["Mấy khoản cần nhớ đầu năm:", "- 15/1 anh Tuấn bên Trường Phát hẹn trả 200tr", "- 20/1 trả tiền thuê kho 55 triệu", "- 2/2 thưởng Tết cho anh em, khoảng 1,2 tỷ", "- chị Yến còn nợ 45tr, chưa hẹn ngày"])
    anh = Image.new("RGB", (1100, 760), "#f7f3e6")
    ve = ImageDraw.Draw(anh)
    chu = lambda co: next((ImageFont.truetype(f, co) for f in ("timesi.ttf", "arial.ttf", "DejaVuSans.ttf") if _co_font(f)), ImageFont.load_default(co))  # noqa: E731
    for y in range(120, 740, 70):
        ve.line((40, y, 1060, y), fill="#b9cbe0", width=2)
    ve.text((60, 40), "Sổ nợ tháng 1", font=chu(44), fill="#1b2a6b")
    for i, d in enumerate(["6/1   thu Đại lý Phú Quý        190tr", "9/1   trả xi măng Hoàng Long    350tr", "14/1  thu chị Yến                45tr", "21/1  trả lương                 235tr", "27/1  thu Trường Phát           520tr"]):
        ve.text((60, 132 + i * 105), d, font=chu(36), fill="#1b2a6b")
    anh.rotate(-1.2, expand=True, fillcolor="#8b7f6b").save(RA / "5-anh-so-tay.png", optimize=True)
    excel("6-sao-ke-ngan-hang.xlsx", {"Sao kê": [["SAO KÊ TÀI KHOẢN"], ["Ngày giao dịch", "Diễn giải", "Ghi nợ", "Ghi có", "Số dư"], ["15/12/2026", "Khách chuyển khoản", None, 120_000_000, 940_000_000],
                                                  ["17/12/2026", "Trả tiền điện", 18_000_000, None, 922_000_000], ["21/12/2026", "Đại lý thanh toán", None, 86_000_000, 1_008_000_000]]})


def _co_font(ten: str) -> bool:
    try:
        ImageFont.truetype(ten, 10)
        return True
    except OSError:
        return False


if __name__ == "__main__":
    main()
    print(*sorted(p.name for p in RA.iterdir()))
