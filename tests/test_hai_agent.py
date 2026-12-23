"""Agent soát độc lập, bước so hai bản, và bằng chứng phải khớp với dữ liệu thật. Dùng model giả."""
import unittest

from tests.test_doc_hoa_don import DAU_KY, MAU, NAY, SO_CAI, KhachGia, doc, goi, hd, ket

SAI = hd(tong_thanh_toan=17_000)
VUNG = dict(trang=1, trai=50, tren=60, phai=100, duoi=90, muc_dich="dòng tổng")
TRUNG = hd(doi_tac="Xi măng Hoàng Long", ben_ban="Xi măng Hoàng Long", so_hoa_don="XM-31", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=350_000_000)


def soat(*ds, **doi):
    ds = ds or ({},)
    cot = doc.CONG_CU_SOAT[1]["input_schema"]["properties"]["hoa_don"]["items"]["properties"]
    return goi("ghi_ban_soat", {"hoa_don": [{k: {**hd(), **d, **doi}[k] for k in cot} for d in ds]}, "s1")


def bc(nguon, noi_dung):
    return [{"nguon": nguon, "noi_dung": noi_dung}]


class Goc(unittest.TestCase):
    def chay(self, *luot, lop=doc.Claude, **them):
        k = KhachGia(*[(("tool_use" if x else "end_turn"), x) for x in luot])
        p = doc.bat_dau("t.pdf", "application/pdf", (MAU / "1-thep.pdf").read_bytes(), SO_CAI, "An Bình", NAY, dau_ky=DAU_KY, **them)
        ai = lop(khach=k)
        while not p["xong"]:
            doc.buoc_tiep(p, ai)
        self.assertEqual(k.luot, [])
        return p, k


class AgentSoat(Goc):
    def soat_xem(self, p, s=0):
        return [x for x in doc.ket_qua(p)[s]["xem"] if x["ma"] == "soat"]

    def test_hai_ban_khop(self):
        p, _ = self.chay([goi("ghi_hoa_don", hd())], [soat(ben_ban="Thép Đại Việt", tien_te="VNĐ")])
        h = doc.ket_qua(p)[0]
        self.assertEqual((h["xem"], h["kiem"][-1]["kq"], p["tong_ket"]), ([], "dat", "Đã đọc 1 hóa đơn, đều đạt mọi kiểm tra."))

    def test_agent_soat_khong_thay_gi_cua_agent_xu_ly(self):
        _, k = self.chay([goi("ghi_hoa_don", hd(so_hoa_don="BIMAT-99"))], [soat()])
        gui = k.gui[1]
        self.assertEqual(len(gui["messages"]), 1)
        self.assertNotIn("BIMAT", str(gui["messages"]) + gui["system"])
        self.assertEqual({c["name"] for c in gui["tools"]}, {"phong_to", "ghi_ban_soat"})

    def test_bat_duoc_loi_ma_quy_tac_bo_sot(self):
        self.assertEqual(doc.kiem_tra(hd(han_thanh_toan="2027-02-10"), SO_CAI, NAY), [])
        p, _ = self.chay([goi("ghi_hoa_don", hd(han_thanh_toan="2027-02-10"))], [soat()])
        x = self.soat_xem(p)
        self.assertEqual((len(x), x[0]["chan"]), (1, True))
        self.assertIn("10/02/2027", x[0]["noi_dung"])
        self.assertIn("20/01/2027", x[0]["noi_dung"])

    def test_lech_thi_rut_de_xuat_bo_qua(self):
        lan = [goi("ghi_hoa_don", TRUNG)], [ket(de_xuat="bo_qua", bang_chung=bc("quy_tac", "Số XM-31 đã có"))]
        p, _ = self.chay(*lan, [soat(TRUNG, so_hoa_don="XM-37")])
        self.assertIsNone(doc.ket_qua(p)[0]["de_xuat"])
        p, _ = self.chay(*lan, [soat(TRUNG)])
        self.assertEqual(doc.ket_qua(p)[0]["de_xuat"]["de_xuat"], "bo_qua")

    def test_lech_van_giu_de_xuat_cho_tra_loi(self):
        p, _ = self.chay([goi("ghi_hoa_don", SAI)], [ket()], [soat()])
        self.assertEqual(doc.ket_qua(p)[0]["de_xuat"]["de_xuat"], "cho_tra_loi")
        self.assertEqual(len(self.soat_xem(p)), 1)

    def test_nhieu_hoa_don_khac_thu_tu_va_bi_bo_sot(self):
        a, b, c = {"so_hoa_don": "A1"}, {"so_hoa_don": "B2"}, {"so_hoa_don": "C3"}
        ghi = [goi("ghi_hoa_don", hd(stt=i, tong_so_hoa_don=2, **x), f"g{i}") for i, x in ((1, a), (2, b))]
        p, _ = self.chay(ghi, [soat(b, a)])
        self.assertEqual([self.soat_xem(p, 0), self.soat_xem(p, 1)], [[], []])
        p, _ = self.chay(ghi, [soat(a, b, c)])
        self.assertIn("C3", self.soat_xem(p, 0)[0]["noi_dung"])
        p, _ = self.chay(ghi, [soat(a)])
        self.assertIn("không thấy", self.soat_xem(p, 1)[0]["noi_dung"])

    def test_phong_to_thi_phai_xem_roi_moi_nop(self):
        p, k = self.chay([goi("ghi_hoa_don", hd())], [goi("phong_to", VUNG, "z"), soat()], [soat()])
        tra = k.gui[2]["messages"][-1]["content"]
        self.assertEqual([x["is_error"] for x in tra], [False, True])
        self.assertEqual(doc.ket_qua(p)[0]["xem"], [])
        self.assertIn("Agent soát: Phóng to để xem lại: dòng tổng", p["buoc"])

    def test_khong_soat_duoc_thi_bao_chu_khong_im_lang(self):
        for luot in ([[]] * 3, [[goi("ghi_ban_soat", {})]] * 3, [[goi("phong_to", VUNG)]] * 3):
            p, k = self.chay([goi("ghi_hoa_don", hd())], *luot)
            h = doc.ket_qua(p)[0]
            self.assertEqual((len(k.gui), h["kiem"][-1]["kq"]), (1 + doc.SO_LUOT_SOAT, "khong"))
            self.assertIn("Chưa được agent thứ hai soát", h["xem"][0]["noi_dung"])

    def test_dich_vu_loi_khi_soat_van_giu_ket_qua(self):
        for loi, cho in ((doc.LoiDoc("Hết lượt"), False), (doc.CanCho(5), True)):
            class Ai(doc.Claude):
                def luot(self, p):
                    if "he_thong" in p:
                        raise loi
                    return super().luot(p)
            p, _ = self.chay([goi("ghi_hoa_don", hd())], lop=Ai)
            self.assertEqual((len(doc.ket_qua(p)), "Hết lượt trong phút" in str(p["buoc"])), (1, cho))

    def test_khong_co_hoa_don_thi_khong_soat(self):
        p, k = self.chay([])
        self.assertEqual((len(k.gui), doc.ket_qua(p)), (1, []))

    def test_gemini_soat_bang_model_khac(self):
        ai = doc.Gemini(khach=object())
        self.assertEqual(ai.model_soat({"model": ai.MODEL}), ai.DU_PHONG)
        self.assertEqual(ai.model_soat({"model": ai.DU_PHONG}), ai.MODEL)


class BangChung(Goc):
    def thu(self, chuan_bi, **doi):
        """Bằng chứng đã lưu, sau khi kết luận được nhận."""
        p, _ = self.chay(*chuan_bi, [ket(**doi)], soat=False)
        return p["ket"][1]["bang_chung"]

    def tu_choi(self, chuan_bi, **doi):
        """Lỗi AI nhận được khi kết luận."""
        _, k = self.chay(*chuan_bi, [ket(**doi)], [ket()], soat=False)
        tra = k.gui[len(chuan_bi) + 1]["messages"][-1]["content"][0]
        self.assertTrue(tra["is_error"])
        return tra["content"]

    def test_nguon_chua_dung_thi_tu_choi(self):
        for nguon in ("phong_to", "tra_so", "thu_ngay_tra"):
            self.assertIn(nguon, self.tu_choi([[goi("ghi_hoa_don", SAI)]], bang_chung=bc(nguon, "Đã xem")))

    def test_so_bia_thi_tu_choi(self):
        tra = [goi("ghi_hoa_don", SAI)], [goi("tra_so", {"ten": "", "so_hoa_don": "XM-31"})]
        self.assertIn("999.000.000", self.tu_choi(tra, bang_chung=bc("tra_so", "Sổ có khoản 999.000.000 đồng")))
        self.assertIn("30/12/2026", self.tu_choi(tra, bang_chung=bc("tra_so", "Khoản này trả ngày 30/12/2026")))
        self.assertIn("999.000", self.tu_choi(tra, ly_do="Lệch 999.000 đồng."))

    def test_so_that_thi_nhan(self):
        tra = [goi("ghi_hoa_don", SAI)], [goi("tra_so", {"ten": "", "so_hoa_don": "XM-31"})]
        for cau in ("Sổ có 350.000.000 đồng, ngày 29/12/2026", "Sổ có khoảng 350 triệu", "Sổ có 0,35 tỷ", "Sổ không có khoản 17.000 nào"):
            self.assertIn("số liệu thu chi", self.thu(tra, bang_chung=bc("tra_so", cau))[0])
        self.assertIn("phần mềm", self.thu([[goi("ghi_hoa_don", SAI)]], bang_chung=bc("quy_tac", "Lệch 6.000 đồng"), ly_do="Tổng lệch 6.000 đồng.")[0])

    def test_so_tren_giay_code_khong_biet_thi_danh_dau(self):
        self.assertIn("chưa đối chiếu được 5.000.000", self.thu([[goi("ghi_hoa_don", SAI)]], bang_chung=bc("hoa_don", "Có dòng đặt cọc 5.000.000"))[0])


if __name__ == "__main__":
    unittest.main()
