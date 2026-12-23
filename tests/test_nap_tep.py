"""Nạp danh sách thu chi từ file bất kỳ."""
import sys
import unittest
import zipfile
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

import openpyxl

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "web"))
import nap_tep as nap  # noqa: E402
from doc_hoa_don import CanCho, LoiDoc  # noqa: E402

NAY = date(2026, 12, 23)
THU = GOC / "web" / "mau" / "thu-nap"


class AiGia:
    def __init__(self, *tra):
        self.tra, self.hoi = list(tra), []

    def luot(self, p):
        self.hoi.append(p["tai_lieu"])
        x = self.tra.pop(0)
        if isinstance(x, Exception):
            raise x
        return True, [("1", p["cong_cu"][0]["name"], x)], ""


def nap_file(ten, *tra, nho=None):
    ai = AiGia(*tra)
    p = nap.bat_dau(ten, (THU / ten).read_bytes(), NAY, nho)
    while not p["xong"]:
        nap.buoc_tiep(p, ai)
    return p, nap.ket_qua(p), ai


def xlsx(*dong):
    wb = openpyxl.Workbook()
    for d in dong:
        wb.active.append(d)
    b = BytesIO()
    wb.save(b)
    return b.getvalue()


def gon(kq):
    return [(k["ngay"], k["loai"], k["dong"], k["da"]) for k in kq["khoan"]]


def chep(khoan, **k):
    dong = [dict(dict(ngay="", loai="Thu", ten="A", ma="", so_tien="", da_tra="", kho_doc=False), **x) for x in khoan]
    return dict(dict(loai_tai_lieu="danh_sach", don_vi="đồng", so_du="", ngay_so_du="", khoan=dong), **k)


class DocChu(unittest.TestCase):
    def test_so_tien(self):
        for chu, so in {"1.200.000 đ": 1.2e6, "1,200,000": 1.2e6, "1.200.000,50": 1200000.5, "1,200.5": 1200.5, "350tr": 350e6, "1,2 tỷ": 1.2e9, "1 tỷ 2": 1.2e9, "3tr5": 3.5e6, "88 triệu": 88e6,
                        "(500)": -500, "-1.000": -1000, "28,5": 28.5, "1.200": 1200, "500k": 5e5, "1.250 triệu": 1.25e6, "2.000.000 VND": 2e6, 7: 7}.items():
            self.assertAlmostEqual(nap.doc_so(chu)[0], so, msg=chu)
        for chu in ("", "abc", "BH-301", "15/01/2027", None, True, "đầu tháng 2", float("nan")):
            self.assertIsNone(nap.doc_so(chu)[0], chu)

    def test_ngay(self):
        for chu, ra in {"15/01/2027": date(2027, 1, 15), "5-1-27": date(2027, 1, 5), "2027-01-15": date(2027, 1, 15), "15/1": date(2027, 1, 15), "20/12": date(2026, 12, 20), "ngày 3 tháng 2": date(2027, 2, 3),
                        46037: date(2026, 1, 15), "31/02/2027": None, "đầu tháng 2": None, "": None}.items():
            self.assertEqual(nap.doc_ngay(chu, NAY), ra, chu)
        self.assertEqual(nap.doc_ngay(datetime(2027, 1, 2, 5), NAY), date(2027, 1, 2))

    def test_ngay_kieu_my(self):
        kq = nap.ket_qua(nap.bat_dau("a.csv", b"Customer,Due date,Amount\nA,01/25/2027,5000000\nB,02/03/2027,6000000\n", NAY))
        self.assertEqual([k["ngay"] for k in kq["khoan"]], ["2027-01-25", "2027-02-03"])


class FileCoBang(unittest.TestCase):
    def test_cong_no_phai_thu(self):
        p, kq, ai = nap_file("1-cong-no-phai-thu.xlsx")
        self.assertEqual(gon(kq), [("2026-12-20", "Thu", 260_000_000, 60_000_000), ("2027-01-08", "Thu", 185_500_000, 0), ("", "Thu", 410_000_000, 0)])
        self.assertEqual(kq["khoan"][2]["loi"], ["ngay"])
        self.assertEqual({x["vi_sao"] for x in kq["bo"]}, {"Dòng tổng cộng", "Đã trả đủ hoặc bằng 0"})
        self.assertEqual(kq["khoan"][0]["goc"], "Tổng hợp, dòng 6")
        self.assertFalse(ai.hoi)

    def test_thieu_han_thi_tinh_tu_ngay_lap(self):
        p, kq, _ = nap_file("1-cong-no-phai-thu.xlsx")
        nap.doi_cot(p, [{**{k: kq["trang"][0][k] for k in ("cot", "loai", "don_vi", "dung")}, "cong_ngay": 30}])
        self.assertEqual(nap.ket_qua(p)["khoan"][2]["ngay"], "2027-01-09")

    def test_csv_thu_chi_trieu_dong(self):
        _, kq, ai = nap_file("2-so-thu-chi.csv")
        self.assertEqual(gon(kq), [("2027-01-05", "Thu", 190e6, 0), ("2027-01-08", "Chi", 235e6, 0), ("2027-01-12", "Chi", 28.5e6, 0), ("2027-01-19", "Thu", 410e6, 0), ("2027-01-25", "Chi", 145e6, 0)])
        self.assertFalse(ai.hoi)

    def test_bang_trong_word(self):
        _, kq, ai = nap_file("3-no-nha-cung-cap.docx")
        self.assertEqual(gon(kq), [("2027-01-14", "Chi", 350e6, 0), ("2027-01-28", "Chi", 192.75e6, 0), ("", "Chi", 88e6, 0)])
        self.assertFalse(ai.hoi)

    def test_sao_ke_chi_lay_so_du(self):
        _, kq, _ = nap_file("6-sao-ke-ngan-hang.xlsx")
        self.assertEqual((kq["khoan"], kq["sao_ke"]), ([], {"so_du": 1_008_000_000, "ngay": "2026-12-21"}))

    def test_hai_trang_phai_thu_phai_tra(self):
        wb = openpyxl.Workbook()
        wb.active.title = "Phải thu"
        for ws in (wb.active, wb.create_sheet("Phải trả")):
            ws.append(["Tên", "Hạn", "Số tiền"])
            ws.append(["A", date(2027, 1, 5), 90_000_000])
        b = BytesIO()
        wb.save(b)
        self.assertEqual([k["loai"] for k in nap.ket_qua(nap.bat_dau("a.xlsx", b.getvalue(), NAY))["khoan"]], ["Thu", "Chi"])

    def test_khong_ro_thu_chi_thi_hoi(self):
        kq = nap.ket_qua(nap.bat_dau("a.xlsx", xlsx(["Tên", "Hạn", "Số tiền"], ["A", "5/1/2027", 90_000_000]), NAY))
        self.assertEqual(kq["khoan"][0]["loi"], ["loai"])

    def test_dau_tru_la_chi(self):
        kq = nap.ket_qua(nap.bat_dau("a.xlsx", xlsx(["Nội dung", "Ngày", "Số tiền"], ["A", "5/1/2027", 90_000_000], ["B", "6/1/2027", -30_000_000]), NAY))
        self.assertEqual(gon(kq), [("2027-01-05", "Thu", 90_000_000, 0), ("2027-01-06", "Chi", 30_000_000, 0)])

    def test_cong_ty_khong_phai_dong_cong(self):
        for chu in ("Công ty A", "Tổng công ty B", "Cong ty C", "Công Thắng"):
            self.assertFalse(nap.la_tong(chu), chu)
        for chu in ("Cộng", "Tổng cộng:", "TỔNG CỘNG", "Cộng tháng 1", "Tong cong", "Total"):
            self.assertTrue(nap.la_tong(chu), chu)

    def test_nho_cach_doc(self):
        _, kq, _ = nap_file("1-cong-no-phai-thu.xlsx")
        t = kq["trang"][0]
        _, moi, _ = nap_file("1-cong-no-phai-thu.xlsx", nho={t["dau_van"]: {"cot": t["cot"], "loai": "Thu", "don_vi": "đồng", "cong_ngay": 15}})
        self.assertEqual(moi["khoan"][2]["ngay"], "2026-12-25")
        _, hong, _ = nap_file("1-cong-no-phai-thu.xlsx", nho={t["dau_van"]: {"cot": ["bay"], "cong_ngay": -5}})
        self.assertEqual(hong["khoan"], kq["khoan"])

    def test_chon_cot_sai_bi_tu_choi(self):
        p, kq, _ = nap_file("2-so-thu-chi.csv")
        for x in (None, [], [{}], [{"cot": ["ngay", "ngay", "", ""], "loai": "", "don_vi": "đồng"}], [{"cot": ["la", "", "", ""], "loai": "", "don_vi": "đồng"}], [{"cot": kq["trang"][0]["cot"], "loai": "", "don_vi": "đồng", "cong_ngay": 999}]):
            with self.assertRaises(LoiDoc):
                nap.doi_cot(p, x)
        self.assertEqual(gon(nap.ket_qua(p)), gon(kq))


class DungAi(unittest.TestCase):
    LA = xlsx(["Ai", "Khi nào", "Bao nhiêu"], ["Anh Tuấn", "15/1/2027", "200tr"], ["Chị Yến", "20/1/2027", "45tr"])

    def cot(self, **k):
        return {"trang": [dict(dict(trang=1, dong_tieu_de=1, cot=[dict(cot=1, vai_tro="ten"), dict(cot=2, vai_tro="ngay"), dict(cot=3, vai_tro="so")], loai="Thu", don_vi="đồng"), **k)]}

    def chay(self, du_lieu, *tra):
        p, ai = nap.bat_dau("a.xlsx", du_lieu, NAY), AiGia(*tra)
        while not p["xong"]:
            nap.buoc_tiep(p, ai)
        return nap.ket_qua(p), ai

    def test_cot_la_thi_hoi_ai(self):
        kq, ai = self.chay(self.LA, self.cot())
        self.assertEqual(gon(kq), [("2027-01-15", "Thu", 200e6, 0), ("2027-01-20", "Thu", 45e6, 0)])
        self.assertEqual(ai.hoi[0][:2], ("text/plain", b""))
        self.assertTrue(any("kiểm tra lại" in g for g in kq["ghi_chu"]))

    def test_ai_tra_cot_ngoai_bang(self):
        kq, _ = self.chay(self.LA, self.cot(cot=[dict(cot=99, vai_tro="ten")], dong_tieu_de=500, trang=1))
        self.assertEqual(kq["khoan"], [])

    def test_het_luot_thi_tu_chon_cot(self):
        for loi in (LoiDoc("Hết lượt."), CanCho(5)):
            kq, _ = self.chay(self.LA, *[loi] * 4)
            self.assertTrue(kq["trang"][0]["dung"])
            self.assertIn("tự chọn cột", kq["ghi_chu"][0])

    def test_ghi_chu_word(self):
        p, kq, ai = nap_file("4-ghi-chu.docx", chep([dict(ngay="15/1", ten="Trường Phát", so_tien="200tr"), dict(ngay="2/2", ten="Thưởng Tết", loai="Chi", so_tien="1,2 tỷ"), dict(ten="Chị Yến", so_tien="54tr")]))
        self.assertEqual(gon(kq), [("2027-01-15", "Thu", 200e6, 0), ("2027-02-02", "Chi", 1.2e9, 0), ("", "Thu", 54e6, 0)])
        self.assertEqual([bool(k["canh"]) for k in kq["khoan"]], [False, False, True])  # 54 không có trong file
        self.assertIn("anh Tuấn", ai.hoi[0][2])

    def test_anh_so_tay(self):
        _, kq, ai = nap_file("5-anh-so-tay.png", {"hong": 1}, chep([dict(ngay="6/1", so_tien="190", kho_doc=True)], don_vi="triệu đồng"))
        self.assertEqual(gon(kq), [("2027-01-06", "Thu", 190e6, 0)])
        self.assertTrue(kq["khoan"][0]["canh"])
        self.assertEqual((ai.hoi[0][0], len(ai.hoi)), ("image/png", 2))

    def test_hoa_don_chuyen_phan_doc_hoa_don(self):
        _, kq, _ = nap_file("5-anh-so-tay.png", chep([], loai_tai_lieu="hoa_don"))
        self.assertTrue(kq["hoa_don"])

    def test_sao_ke_va_tai_lieu_trong(self):
        _, kq, _ = nap_file("5-anh-so-tay.png", chep([], loai_tai_lieu="sao_ke", so_du="1.008.000.000", ngay_so_du="21/12/2026"))
        self.assertEqual(kq["sao_ke"], {"so_du": 1_008_000_000, "ngay": "2026-12-21"})
        with self.assertRaises(LoiDoc):
            nap_file("5-anh-so-tay.png", chep([], loai_tai_lieu="khac"))

    def test_khong_co_ai_thi_bao_loi(self):
        with self.assertRaises(LoiDoc):
            nap_file("5-anh-so-tay.png", LoiDoc("Hết lượt."))


class FileHong(unittest.TestCase):
    def test_bao_loi_de_hieu(self):
        b = BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("word/document.xml", '<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>')
        for d in (b"", b"PK\x03\x04hong", b"\xd0\xcf\x11\xe0cu", b.getvalue(), b"\x00\x01\x02\x00", xlsx()):
            with self.assertRaises(LoiDoc, msg=d[:10]):
                nap.bat_dau("a", d, NAY)

    def test_csv_ma_tieng_viet_cu(self):
        d = "Tên;Hạn;Phải thu\nĐại lý;5/1/2027;9.000.000\n".encode("utf-16")
        self.assertEqual(gon(nap.ket_qua(nap.bat_dau("a.csv", d, NAY))), [("2027-01-05", "Thu", 9_000_000, 0)])


if __name__ == "__main__":
    unittest.main()
