"""Các tình huống agent dễ sai: kết luận khi chưa xem kết quả, tự sửa số, bỏ sót hóa đơn."""
import json
import unittest

from tests.test_doc_hoa_don import DAU_KY, MAU, NAY, SO_CAI, KhachGia, doc, goi, hd, ket

SAI = hd(tong_thanh_toan=17_000)
VUNG = dict(trang=1, trai=50, tren=60, phai=100, duoi=90, muc_dich="dòng tổng")
THU = {"stt": 1, "nguoi_nhan": "Thép Đại Việt", "noi_dung": "Xin gửi lại hóa đơn."}


class LogicAgent(unittest.TestCase):
    def chay(self, *luot):
        k = KhachGia(*[(("tool_use" if x else "end_turn"), x) for x in luot])
        p = doc.bat_dau("t.pdf", "application/pdf", (MAU / "1-thep.pdf").read_bytes(), SO_CAI, "An Bình", NAY, dau_ky=DAU_KY, soat=False)
        while not p["xong"]:
            doc.buoc_tiep(p, doc.Claude(khach=k))
        return p, k

    @staticmethod
    def tra(k, luot):
        """Kết quả công cụ AI nhận được sau lượt thứ `luot`, tính từ 1."""
        return k.gui[luot]["messages"][-1]["content"]

    def test_khong_tu_sua_so_khi_chua_xem_lai(self):
        p, k = self.chay([goi("ghi_hoa_don", SAI)], [goi("ghi_hoa_don", hd())], [ket()])
        self.assertTrue(self.tra(k, 2)[0]["is_error"])
        self.assertEqual(p["hoa_don"][1]["tong_thanh_toan"], 17_000)

    def test_xem_va_sua_cung_luot_thi_chua_tinh_la_da_xem(self):
        p, k = self.chay([goi("ghi_hoa_don", SAI)], [goi("phong_to", VUNG, "z"), goi("ghi_hoa_don", hd())], [ket()])
        self.assertTrue(self.tra(k, 2)[1]["is_error"])
        self.assertEqual(p["hoa_don"][1]["tong_thanh_toan"], 17_000)

    def test_sua_so_thi_bao_cho_nguoi_duyet(self):
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [goi("phong_to", VUNG, "z")], [goi("ghi_hoa_don", hd())])
        xem = doc.ket_qua(p)[0]["xem"]
        self.assertTrue(any("17.000" in x["noi_dung"] and "11.000" in x["noi_dung"] for x in xem), xem)

    def test_doc_lai_thi_bo_thu_cu(self):
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [goi("soan_thu", THU, "s"), goi("phong_to", VUNG, "z")], [goi("ghi_hoa_don", hd())])
        self.assertIsNone(doc.ket_qua(p)[0]["thu"])

    def test_khong_ket_luan_cung_luot_voi_cong_cu_tim_hieu(self):
        for truoc in ([goi("ghi_hoa_don", SAI), ket()],):
            _, k = self.chay(truoc, [ket()])
            self.assertTrue(self.tra(k, 1)[1]["is_error"])
        for cc in (goi("tra_so", {"ten": "Thép", "so_hoa_don": ""}, "t"), goi("phong_to", VUNG, "z")):
            _, k = self.chay([goi("ghi_hoa_don", SAI)], [cc, ket()], [ket()])
            self.assertTrue(self.tra(k, 2)[1]["is_error"])

    def test_goi_ket_luan_truoc_thu_trong_cung_luot_van_duoc(self):
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [ket(viec=[]), goi("soan_thu", THU, "s")])
        self.assertEqual(p["ket"][1]["de_xuat"], "cho_tra_loi")

    def test_trung_trong_mot_tai_lieu_chi_bao_to_sau(self):
        a, b = hd(stt=1, tong_so_hoa_don=2), hd(stt=2, tong_so_hoa_don=2)
        p, _ = self.chay([goi("ghi_hoa_don", a, "a"), goi("ghi_hoa_don", b, "b")], [ket(stt=2, de_xuat="bo_qua")])
        ra = doc.ket_qua(p)
        self.assertEqual([[x["ma"] for x in h["xem"]] for h in ra], [[], ["trung"]])

    def test_cung_so_hoa_don_nhung_khac_tien_thi_khong_bo_qua(self):
        x = hd(doi_tac="Xi măng Hoàng Long", so_hoa_don="XM-31", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=500_000_000)
        p, k = self.chay([goi("ghi_hoa_don", x)], [ket(de_xuat="bo_qua")], [ket()])
        self.assertTrue(self.tra(k, 2)[0]["is_error"])
        self.assertIn("350.000.000", str(self.tra(k, 1)))

    def test_co_han_roi_thi_khong_goi_y_ngay_khac(self):
        p, k = self.chay([goi("ghi_hoa_don", SAI)], [goi("thu_ngay_tra", {"stt": 1, "ngay": ["2027-02-15"]}, "n")], [ket(ngay_goi_y="2027-02-15")], [ket()])
        self.assertTrue(self.tra(k, 3)[0]["is_error"])

    def test_viec_va_bang_chung_rong_thi_tu_choi(self):
        for doi in ({"viec": [" "]}, {"bang_chung": [{"nguon": "hoa_don", "noi_dung": " "}]}):
            _, k = self.chay([goi("ghi_hoa_don", SAI)], [ket(**doi)], [ket()])
            self.assertTrue(self.tra(k, 2)[0]["is_error"])

    def test_luu_y_thi_bao_ai_con_phai_ket_luan(self):
        _, k = self.chay([goi("ghi_hoa_don", hd(luu_y=["Chữ ký bị mờ"]))], [ket(de_xuat="them")])
        self.assertIn("ket_luan", str(self.tra(k, 1)))

    def test_con_thieu_hoa_don_thi_bao_ai(self):
        _, k = self.chay([goi("ghi_hoa_don", hd(tong_so_hoa_don=2))], [goi("ghi_hoa_don", hd(stt=2, tong_so_hoa_don=2, so_hoa_don="B2"))])
        self.assertIn("1 trong 2", str(self.tra(k, 1)))

    def test_ai_dung_khi_chua_ket_luan_thi_nhac_mot_lan(self):
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [], [ket()])
        self.assertEqual(p["ket"][1]["de_xuat"], "cho_tra_loi")
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [], [])
        self.assertTrue(any("chưa đưa ra đề xuất" in x["noi_dung"] for x in doc.ket_qua(p)[0]["xem"]))

    def test_dung_som_van_bao_thieu_hoa_don(self):
        p, _ = self.chay(*[[goi("ghi_hoa_don", hd(tong_so_hoa_don=3))]] * doc.SO_LUOT_TOI_DA)
        self.assertTrue(any("có 3 hóa đơn" in x["noi_dung"] for x in doc.ket_qua(p)[0]["xem"]))

    def test_ai_hong_hai_lan_van_giu_hoa_don_da_doc(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", SAI)]), ("max_tokens", []), ("max_tokens", []))
        p = doc.bat_dau("t.pdf", "application/pdf", b"%PDF-1", SO_CAI, "An Bình", NAY, soat=False)
        while not p["xong"]:
            doc.buoc_tiep(p, doc.Claude(khach=k))
        self.assertEqual(len(doc.ket_qua(p)), 1)

    def test_co_ghi_han_nhung_khong_ra_ngay(self):
        loi = doc.kiem_tra(hd(han_thanh_toan="", trich_han="Trong vòng 30 ngày"), [], NAY)
        self.assertIn("30 ngày", str(loi))

    def test_tra_so_uu_tien_dung_so_hoa_don(self):
        so = [{"ten": "Thép Đại Việt", "ma": f"T{i}", "ngay": "2027-01-01", "loai": "Chi", "dong": 1, "da_tra": 0} for i in range(30)]
        ra = doc.tra_so(so, "Thép Đại Việt", "T29")
        self.assertEqual((ra[0]["ma"], len(ra)), ("T29", 10))


if __name__ == "__main__":
    unittest.main()
