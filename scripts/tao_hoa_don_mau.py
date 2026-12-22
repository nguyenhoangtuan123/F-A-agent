"""Tạo 5 hóa đơn mẫu (công ty và số liệu hư cấu) để thử agent đọc hóa đơn. Cần font Arial (Windows)."""
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

RA = Path(__file__).resolve().parents[1] / "web" / "mau"
FONT = Path("C:/Windows/Fonts")
TA = "Công ty TNHH Vật liệu An Bình"

# Hóa đơn 2 cố ý ghi sai tổng; 3 trùng với sổ ví dụ; 4 không ghi hạn thanh toán.
MAU = [
    dict(tep="1-thep.pdf", ban="Công ty TNHH Thép Đại Việt", mst="0101234567", mua=TA, so="TH-25", lap=date(2026, 12, 18), han=date(2027, 1, 20),
         dong=[("Thép cây D10", "kg", 6000, 15500), ("Thép cây D16", "kg", 4000, 15200)], thue=10),
    dict(tep="2-xang-dau.png", ban="Cửa hàng Xăng dầu Sông Lam", mst="0109876543", mua=TA, so="XD-448", lap=date(2026, 12, 19), han=date(2027, 1, 5),
         dong=[("Dầu diesel", "lít", 800, 18500), ("Xăng RON 95", "lít", 300, 20400)], thue=10, sai_tong=2_700_000),
    dict(tep="3-xi-mang.pdf", ban="Công ty CP Xi măng Hoàng Long", mst="0105556667", mua=TA, so="XM-31", lap=date(2026, 12, 15), han=date(2026, 12, 29),
         dong=[("Xi măng PCB40", "tấn", 200, 1_620_370)], thue=8),
    dict(tep="4-van-chuyen.pdf", ban="Công ty Vận tải Bình Minh", mst="0102223334", mua=TA, so="VT-077", lap=date(2026, 12, 20), han=None,
         dong=[("Vận chuyển vật liệu, tuyến nội thành", "chuyến", 24, 1_250_000)], thue=8),
    dict(tep="5-ban-hang.pdf", ban=TA, mst="0107778889", mua="Đại lý Phú Quý", so="HD-136", lap=date(2026, 12, 21), han=date(2027, 2, 3),
         dong=[("Xi măng PCB40", "tấn", 50, 1_750_000), ("Thép cây D10", "kg", 5000, 16800)], thue=10),
]


def vnd(so):
    return f"{so:,.0f}".replace(",", ".")


def noi_dung(m):
    """Trả về các chữ cần vẽ: (x, y tính từ trên, cỡ, đậm, chữ, căn phải)."""
    truoc = sum(sl * gia for *_, sl, gia in m["dong"])
    thue = round(truoc * m["thue"] / 100)
    tong = truoc + thue + m.get("sai_tong", 0)
    c = [(50, 60, 15, 1, m["ban"], 0), (50, 80, 10, 0, f"Mã số thuế: {m['mst']}", 0), (545, 60, 10, 0, "HÓA ĐƠN MẪU, KHÔNG CÓ GIÁ TRỊ", 1),
         (297, 130, 20, 1, "HÓA ĐƠN GIÁ TRỊ GIA TĂNG", 2), (50, 170, 11, 0, f"Số hóa đơn: {m['so']}", 0), (50, 188, 11, 0, f"Ngày lập: {m['lap']:%d/%m/%Y}", 0),
         (50, 214, 11, 0, f"Đơn vị mua hàng: {m['mua']}", 0), (50, 254, 10, 1, "Hàng hóa, dịch vụ", 0), (300, 254, 10, 1, "ĐVT", 1), (365, 254, 10, 1, "Số lượng", 1), (450, 254, 10, 1, "Đơn giá", 1), (545, 254, 10, 1, "Thành tiền", 1)]
    y = 280
    for ten, dvt, sl, gia in m["dong"]:
        c += [(50, y, 10, 0, ten, 0), (300, y, 10, 0, dvt, 1), (365, y, 10, 0, vnd(sl), 1), (450, y, 10, 0, vnd(gia), 1), (545, y, 10, 0, vnd(sl * gia), 1)]
        y += 22
    y += 14
    for nhan, so, dam in [("Cộng tiền hàng", truoc, 0), (f"Thuế GTGT {m['thue']}%", thue, 0), ("Tổng cộng thanh toán", tong, 1)]:
        c += [(300, y, 11, dam, nhan, 0), (545, y, 11, dam, vnd(so), 1)]
        y += 20
    if m["han"]:
        c.append((50, y + 14, 11, 1, f"Hạn thanh toán: {m['han']:%d/%m/%Y}", 0))
    c.append((50, y + 36, 10, 0, "Đơn vị tính: đồng Việt Nam", 0))
    return c, [240, 262, 280 + 22 * len(m["dong"]) - 8]


def pdf(m):
    v = Canvas(str(RA / m["tep"]), pagesize=A4, invariant=1)
    v.setTitle(f"Hóa đơn mẫu {m['so']}")
    chu, ke = noi_dung(m)
    for x, y, co, dam, t, can in chu:
        v.setFont("Dam" if dam else "Thuong", co)
        (v.drawString, v.drawRightString, v.drawCentredString)[can](x, A4[1] - y, t)
    for y in ke:
        v.line(50, A4[1] - y, 545, A4[1] - y)
    v.save()


def anh(m):
    """Giả ảnh chụp: giấy hơi nghiêng trên mặt bàn."""
    k = 2
    giay = Image.new("RGB", (595 * k, 500 * k), "#f6f2e6")
    v = ImageDraw.Draw(giay)
    chu, ke = noi_dung(m)
    for x, y, co, dam, t, can in chu:
        f = ImageFont.truetype(str(FONT / ("arialbd.ttf" if dam else "arial.ttf")), co * k)
        v.text((x * k, y * k), t, font=f, fill="#26262e", anchor=("ls", "rs", "ms")[can])
    for y in ke:
        v.line((50 * k, y * k, 545 * k, y * k), fill="#555", width=k)
    ban = Image.new("RGB", (1360, 1180), "#7a6552")
    nghieng = giay.convert("RGBA").rotate(-2.2, expand=True, resample=Image.Resampling.BICUBIC)
    ban.paste(nghieng, (65, 65), nghieng)
    ban.save(RA / m["tep"], optimize=True)


if __name__ == "__main__":
    RA.mkdir(parents=True, exist_ok=True)
    pdfmetrics.registerFont(TTFont("Thuong", str(FONT / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("Dam", str(FONT / "arialbd.ttf")))
    for mau in MAU:
        (pdf if mau["tep"].endswith("pdf") else anh)(mau)
        print(mau["tep"])
