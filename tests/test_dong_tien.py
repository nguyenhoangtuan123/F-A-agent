"""Trợ lý dòng tiền: phép tính, file Excel và các bước trên trang web."""
from datetime import date
from io import BytesIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import openpyxl
from streamlit.testing.v1 import AppTest

import dong_tien as dt

DAU = {"bat_dau": date(2026, 12, 3), "tong_tien": 65, "han_che": 15, "du_phong": 10}


def khoan(ngay, loai, ten, so, da_tra=0, **them):
    return {"Ngày dự kiến": ngay, "Loại": loai, "Đối tác / nội dung": ten, "Giá trị đợt": so, "Đã thanh toán": da_tra,
            "Hoãn được?": them.get("hoan"), "Khách thường trễ (ngày)": them.get("tre"), "Nhóm chi": them.get("nhom")}


def du_lieu(*dong, dau=DAU):
    dl, loi, _ = dt.kiem_tra(dau, list(dong))
    assert not loi, loi
    return dl


LUONG = khoan(date(2026, 12, 6), "Chi", "Lương nhân viên", 70)
KHACH_A = khoan(date(2026, 12, 10), "Thu", "Khách hàng A", 60, 20)


class TinhToan(unittest.TestCase):
    def test_vi_du_trong_dac_ta(self):
        dl = du_lieu(LUONG, KHACH_A)
        tuan = dt.du_bao(dl)
        self.assertEqual((tuan[0].cuoi, tuan[1].cuoi, len(tuan)), (-20, 20, 13))
        self.assertEqual(dt.thieu(dl, tuan), 30)
        cach, da_thu = dt.goi_y(dl)
        self.assertEqual([p.ten for p in cach], ["Đề nghị Khách hàng A trả sớm"])
        self.assertLessEqual(da_thu, 10)
        self.assertEqual(dt.du_bao(dl, "thuong", cach)[0].thap_nhat, 20)
        self.assertEqual(dt.du_bao(dl)[0].cuoi, -20)

    def test_thieu_giua_tuan_du_cuoi_tuan_van_du(self):
        dl = du_lieu(khoan(date(2026, 12, 4), "Chi", "Lương", 70), khoan(date(2026, 12, 8), "Thu", "A", 40))
        t = dt.du_bao(dl)[0]
        self.assertEqual((t.thap_nhat, t.ngay_thap, t.cuoi), (-20, date(2026, 12, 4), 20))

    def test_qua_han(self):
        dl = du_lieu(khoan(date(2026, 11, 1), "Thu", "Khách cũ", 100), khoan(date(2026, 11, 1), "Chi", "NCC", 5))
        t = dt.du_bao(dl)
        self.assertEqual((t[0].thu, t[0].chi), (0, 5))
        self.assertEqual([k.ten for k in dt.no_qua_han(dl)], ["Khách cũ"])

    def test_kich_ban_doi_ngay_thu_khong_doi_ngay_chi(self):
        dl = du_lieu(LUONG, khoan(date(2026, 12, 10), "Thu", "A", 40, tre=7))
        self.assertEqual([next(t.so for t in dt.du_bao(dl, k) if t.thu) for k in dt.KICH_BAN], [2, 3, 5])
        self.assertEqual({dt.du_bao(dl, k)[0].chi for k in dt.KICH_BAN}, {70})

    def test_hoan_va_chia_giu_nguyen_tong_tien(self):
        dl = du_lieu(khoan(date(2026, 12, 6), "Chi", "Thép", 75, hoan="Có"))
        for p in dt.cac_phuong_an(dl):
            self.assertEqual(sum(t.chi for t in dt.du_bao(dl, "thuong", (p,))), 75)
        khong = du_lieu(khoan(date(2026, 12, 6), "Chi", "Thép", 75))
        self.assertEqual(dt.cac_phuong_an(khong), [])

    def test_phan_bo_theo_uu_tien_va_khong_khuyen_tieu_tien_cua_tuan_sau(self):
        dl = du_lieu(khoan(date(2026, 12, 4), "Chi", "Lương", 30), khoan(date(2026, 12, 5), "Chi", "Nhập hàng", 40))
        kq = {d["nhom"]: (d["co"], d["thieu"]) for d in dt.phan_bo(dl, 1)["dong"]}
        self.assertEqual((kq["Lương"], kq["Nhập hàng"], kq["Giữ dự phòng"]), ((30, 0), (20, 20), (0, 10)))
        sau = du_lieu(khoan(date(2027, 1, 20), "Chi", "Lương", 35))
        kq = dt.phan_bo(sau, 1)
        self.assertEqual((kq["con_lai"], kq["dung_them"]), (40, 5))

    def test_bao_loi_de_hieu(self):
        dl, loi, _ = dt.kiem_tra(DAU, [khoan(None, "Thu", "A", 5), khoan(date(2026, 12, 9), "Chi", "B", -1), khoan(date(2026, 12, 9), "Chi", "C", 5, 6)])
        self.assertIsNone(dl)
        self.assertEqual(len(loi), 3)
        self.assertTrue(loi[0].startswith("Dòng 1 (A): chưa có ngày"))
        _, _, nhac = dt.kiem_tra(DAU, [LUONG, LUONG])
        self.assertIn("giống hệt dòng 1", nhac[0])

    def test_excel_mo_lai_giong_het(self):
        dau, dong = dt.vi_du(date(2026, 12, 22))
        tep = dt.ghi_excel(dau, dong)
        self.assertEqual(dt.kiem_tra(*dt.doc_excel(BytesIO(tep)))[0], dt.kiem_tra(dau, dong)[0])
        la = dt.ghi_excel(DAU, [khoan(date(2026, 12, 6), "Chi", "=1+1", 1)])
        self.assertEqual(openpyxl.load_workbook(BytesIO(la))["Lịch thu chi"]["C6"].data_type, "s")
        with self.assertRaisesRegex(ValueError, "Không mở được"):
            dt.doc_excel(BytesIO(b"khong phai excel"))

    def test_so_tien_kieu_viet(self):
        self.assertEqual([dt.tien(x) for x in (1250, -20, "1250.5", 0)], ["1.250 triệu", "-20 triệu", "1.250,5 triệu", "0 triệu"])


class TrangWeb(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory(); self.addCleanup(tam.cleanup)
        self.tep = Path(tam.name) / "luu.xlsx"
        env = patch.dict(os.environ, {"DONG_TIEN_FILE": str(self.tep)}); env.start(); self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(Path(__file__).parents[1] / "dong_tien_app.py"), default_timeout=30).run()

    def on(self):
        self.assertEqual([e.value for e in self.app.exception], [])
        return " ".join(m.value for m in self.app.markdown)

    def buoc(self, so):
        self.app.session_state["chuyen"] = ["1. Số liệu", "2. Dự báo", "3. Xoay tiền", "4. Chia tiền", "5. Việc cần làm"][so - 1]
        self.app.run()
        return self.on()

    def test_di_het_nam_buoc_voi_vi_du(self):
        self.on()
        self.app.button(key="mo_vi_du").click().run()
        self.assertIn("Tuần 7 hụt 395 triệu", self.on())
        self.app.button(key="toi_3").click().run()
        self.assertIn("Đang hụt 395 triệu", self.on())
        self.app.button(key="goi_y").click().run()
        self.assertIn("Đủ tiền cả 13 tuần", self.on())
        self.assertIn("Để dành", " ".join(str(d.value.columns.tolist()) for d in (self.buoc(4), self.app.dataframe)[1]))
        self.assertIn("chưa chắc chắn", self.on())
        self.assertIn("Xin hoãn", self.buoc(5) + " ".join(c.value for c in self.app.code))
        self.assertIn("Đủ tiền cả 13 tuần", self.buoc(3))  # lựa chọn còn nguyên khi quay lại
        self.assertFalse(self.tep.exists())  # số liệu ví dụ không ghi đè số liệu thật

    def test_luu_va_mo_lai(self):
        self.app.session_state["dau_ky"], self.app.session_state["dong"], self.app.session_state["phien_ban"] = DAU, [LUONG, KHACH_A], 1
        self.app.run(); self.on()
        next(b for b in self.app.button if b.label == "Lưu và xem dự báo").click().run()
        self.assertIn("Tuần 1 thiếu 20 triệu", self.on())
        self.assertEqual(len(dt.doc_excel(str(self.tep))[1]), 2)

    def test_chua_co_so_lieu(self):
        self.buoc(3)
        self.assertTrue(self.app.button(key="ve_1"))
        self.app.button(key="ve_1").click().run(); self.on()
        self.app.button(key="mo_trong").click().run(); self.on()
        next(b for b in self.app.button if b.label == "Lưu và xem dự báo").click().run(); self.on()
        self.assertIn("Tổng tiền đang có", self.app.error[0].value)


if __name__ == "__main__":
    unittest.main()
