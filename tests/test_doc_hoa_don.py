"""Agent đọc hóa đơn: quy tắc kiểm tra và vòng gọi công cụ, dùng model giả nên không tốn tiền API."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from types import SimpleNamespace as N
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
import doc_hoa_don as doc  # noqa: E402

NAY = date(2026, 12, 22)
SO_CAI = [{"ten": "Nhà cung cấp xi măng", "ma": "XM-31", "ngay": "2026-12-29", "loai": "Chi", "dong": 350_000_000},
          {"ten": "Nhà cung cấp xi măng", "ma": "XM-35", "ngay": "2027-02-24", "loai": "Chi", "dong": 250_000_000}]
CHUAN = dict(stt=1, tong_so_hoa_don=1, luu_y=[], loai="Chi", ben_ban="Công ty TNHH Thép Đại Việt", ma_so_thue_ben_ban="0101234567", ben_mua="An Bình", doi_tac="Công ty TNHH Thép Đại Việt",
             so_hoa_don="TH-25", ngay_lap="2026-12-18", han_thanh_toan="2027-01-20", noi_dung="Thép cây", tien_te="VND",
             dong_hang=[dict(ten="Thép", so_luong=10, don_gia=1000, thanh_tien=10_000)], cong_truoc_thue=10_000, thue_suat=10, tien_thue=1000,
             tong_thanh_toan=11_000, da_thanh_toan=False, trich_tong="11.000", trich_han="20/01/2027", kho_doc=[])


def hd(**doi):
    return {**deepcopy(CHUAN), **doi}


def ma(h, so_cai=(), khac=()):
    return {x["ma"]: x["chan"] for x in doc.kiem_tra(h, list(so_cai), NAY, khac)}


def goi(ten, vao, i="t1"):
    return N(type="tool_use", name=ten, input=vao, id=i)


class KhachGia:
    def __init__(self, *luot):
        self.luot, self.gui = list(luot), []
        self.beta = N(messages=N(create=self._create))

    def _create(self, **kw):
        self.gui.append({**kw, "messages": list(kw["messages"])})
        ly_do, noi_dung = self.luot.pop(0)
        return N(stop_reason=ly_do, content=noi_dung)


class QuyTac(unittest.TestCase):
    def test_hoa_don_dung_thi_dat(self):
        self.assertEqual(ma(hd()), {})

    def test_so_hoc(self):
        self.assertEqual(ma(hd(tong_thanh_toan=12_000)), {"so_hoc": True})
        self.assertIn("so_hoc", ma(hd(dong_hang=[dict(ten="A", so_luong=9, don_gia=1000, thanh_tien=10_000)])))
        self.assertIn("so_hoc", ma(hd(thue_suat=8)))

    def test_lam_tron_khong_bao_loi(self):
        self.assertEqual(ma(hd(dong_hang=[dict(ten="A", so_luong=3, don_gia=3333.33, thanh_tien=10_000)])), {})

    def test_trung_so_va_trung_trong_dot(self):
        xm = hd(doi_tac="Công ty CP Xi măng Hoàng Long", so_hoa_don="xm 31")
        self.assertTrue(ma(xm, SO_CAI)["trung"])
        self.assertNotIn("trung", ma(hd(so_hoa_don="XM-31"), SO_CAI))  # cùng số nhưng khác nhà cung cấp
        self.assertTrue(ma(hd(), khac=[{"so_hoa_don": "TH25", "doi_tac": "Thép Đại Việt"}])["trung"])

    def test_thieu_va_can_nguoi_quyet(self):
        self.assertTrue(ma(hd(han_thanh_toan=""))["han"])
        self.assertTrue(ma(hd(tong_thanh_toan=None))["thieu"])
        self.assertTrue(ma(hd(tien_te="USD"))["tien_te"])
        self.assertTrue(ma(hd(da_thanh_toan=True))["da_tra"])
        self.assertTrue(ma(hd(han_thanh_toan="2026-12-01"))["ngay"])

    def test_bat_thuong(self):
        h = hd(doi_tac="Nhà cung cấp xi măng", dong_hang=[], cong_truoc_thue=None, tien_thue=None, thue_suat=None, tong_thanh_toan=2_000_000_000)
        self.assertIn("bat_thuong", ma(h, SO_CAI))

    def test_bang_kiem_khong_noi_dat_khi_chua_kiem_duoc(self):
        def kq(h):
            return [x["kq"] for x in doc.bang_kiem(h, doc.kiem_tra(h, SO_CAI, NAY), SO_CAI)]
        self.assertEqual(kq(hd()), ["dat"] * 6 + ["khong"])
        self.assertEqual(kq(hd(tien_thue=None, ma_so_thue_ben_ban="", so_hoa_don="", han_thanh_toan="")), ["khong", "xem", "khong", "xem", "khong", "dat", "khong"])

    def test_tep(self):
        doc.kiem_tep("application/pdf", b"%PDF-1.7")
        for mime, d in [("text/html", b"<html>"), ("application/pdf", b"MZ"), ("image/png", b"\x89PNG\r\n\x1a\n" + b"0" * doc.CO_TOI_DA)]:
            with self.assertRaises(doc.LoiDoc):
                doc.kiem_tep(mime, d)


class Agent(unittest.TestCase):
    def bat(self):
        return doc.bat_dau("a.pdf", "application/pdf", b"%PDF-1", SO_CAI, "An Bình", NAY)

    def chay(self, p, k):
        while not p["xong"]:
            doc.buoc_tiep(p, doc.Claude(khach=k))
        return p

    def test_hoa_don_dung_chi_ton_mot_luot(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd())]))
        p = self.chay(self.bat(), k)
        self.assertEqual((len(k.gui), doc.ket_qua(p)[0]["xem"], p["tong_ket"]), (1, [], "Đã đọc 1 hóa đơn, đều đạt mọi kiểm tra."))

    def test_doc_sai_roi_tu_sua(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(tong_thanh_toan=17_000))]),
                     ("tool_use", [goi("ghi_hoa_don", hd(luu_y=["Mờ con dấu"]), "t2")]))
        ra = doc.ket_qua(self.chay(self.bat(), k))
        self.assertEqual(ra[0]["tong_thanh_toan"], 11_000)
        self.assertEqual([x["ma"] for x in ra[0]["xem"]], ["ai"])
        self.assertIn("lệch 6.000", k.gui[1]["messages"][-1]["content"][0]["content"])
        self.assertEqual(k.gui[1]["messages"][:1], k.gui[0]["messages"])  # lịch sử chỉ thêm

    def test_tai_lieu_ghi_sai_that_thi_dung_sau_hai_luot(self):
        sai = ("tool_use", [goi("ghi_hoa_don", hd(tong_thanh_toan=17_000))])
        for lan_hai in (sai, ("end_turn", [N(type="text", text="Đúng như tài liệu")])):
            k = KhachGia(sai, lan_hai)
            ra = doc.ket_qua(self.chay(self.bat(), k))
            self.assertEqual((len(k.gui), [x["ma"] for x in ra[0]["xem"]]), (2, ["so_hoc"]))

    def test_trung_va_thieu_han_khong_ton_them_luot(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(doi_tac="Xi măng Hoàng Long", so_hoa_don="XM-31", han_thanh_toan="", trich_han=""))]))
        ra = doc.ket_qua(self.chay(self.bat(), k))
        self.assertEqual({x["ma"] for x in ra[0]["xem"]}, {"trung", "han"})

    def test_so_cai_khong_gui_cho_ai(self):
        h = hd(doi_tac="Xi măng", so_hoa_don="XM-31", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=2_000_000_000)
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", h)]), ("end_turn", []))
        p = self.chay(self.bat(), k)
        self.assertEqual(doc.ket_qua(p)[0]["doi_tac"], "Nhà cung cấp xi măng")
        gui = str(k.gui[1]["messages"][0]) + str(k.gui[1]["messages"][2])
        self.assertIn("bất thường", gui)
        for x in ("Nhà cung cấp xi măng", "300.000.000", "XM-31"):
            self.assertNotIn(x, gui)

    def test_nhieu_hoa_don(self):
        a, b = hd(tong_so_hoa_don=2), hd(stt=2, tong_so_hoa_don=2, so_hoa_don="TH-26")
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", a)]), ("tool_use", [goi("ghi_hoa_don", b)]))
        self.assertEqual(len(doc.ket_qua(self.chay(self.bat(), k))), 2)
        p = self.chay(self.bat(), KhachGia(("tool_use", [goi("ghi_hoa_don", a)]), ("end_turn", [])))
        self.assertIn("có 2 hóa đơn", doc.ket_qua(p)[0]["xem"][0]["noi_dung"])

    def test_khong_phai_hoa_don(self):
        p = self.chay(self.bat(), KhachGia(("end_turn", [N(type="text", text="Đây là thực đơn.")])))
        self.assertEqual((doc.ket_qua(p), p["tong_ket"]), ([], "Đây là thực đơn."))

    def test_tu_choi_va_cat_giua_khong_chay_cong_cu(self):
        for ly_do in ("refusal", "max_tokens"):
            p = self.bat()
            with self.assertRaises(doc.LoiDoc):
                self.chay(p, KhachGia(*[(ly_do, [goi("ghi_hoa_don", hd())])] * 2))
            self.assertEqual(p["hoa_don"], {})

    def test_tham_so_sai_tra_loi_cho_model(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", {"stt": 1})]))
        p = doc.buoc_tiep(self.bat(), doc.Claude(khach=k))
        self.assertTrue(p["tin"][-1]["content"][0]["is_error"])
        self.assertEqual(doc.ket_qua(p), [])

    def test_gemini(self):
        from google.genai import types as t
        luot = [t.Content(role="model", parts=[t.Part(function_call=t.FunctionCall(id="g1", name="ghi_hoa_don", args=hd(tong_thanh_toan=17_000)), thought_signature=b"x")]),
                t.Content(role="model", parts=[t.Part(text="nghĩ", thought=True), t.Part(text="Đã đọc.")])]
        gui = []

        def tao(**kw):
            gui.append(list(kw["contents"]))
            return N(candidates=[N(finish_reason=t.FinishReason.STOP, content=luot[len(gui) - 1])])
        p, ai = self.bat(), doc.Gemini(khach=N(models=N(generate_content=tao)))
        while not p["xong"]:
            doc.buoc_tiep(p, ai)
        self.assertEqual((doc.ket_qua(p)[0]["tong_thanh_toan"], p["tong_ket"]), (17_000, "Đã đọc 1 hóa đơn, 1 cần xem."))
        self.assertEqual(gui[1][1].parts[0].thought_signature, b"x")
        self.assertEqual(gui[1][2].parts[0].function_response.id, "g1")

    def test_het_luot_theo_phut_thi_cho(self):
        from google.genai import errors
        def loi(han_muc):
            def tao(**kw):
                raise errors.ClientError(429, {"error": {"code": 429, "message": "quota", "details": [{"violations": [{"quotaId": han_muc}]}, {"retryDelay": "20s"}]}})
            return doc.Gemini(khach=N(models=N(generate_content=tao)))
        p = doc.buoc_tiep(self.bat(), loi("RequestsPerMinute"))
        self.assertEqual((p["cho"], p["luot"], p["xong"]), (21, 0, False))
        with self.assertRaises(doc.LoiDoc):
            doc.buoc_tiep(self.bat(), loi("RequestsPerDay"))

    def test_loi_giua_chung_van_giu_ket_qua(self):
        class Ai(doc.Claude):
            def luot(self, p):
                if p["hoa_don"]:
                    raise doc.LoiDoc("Hết lượt")
                return super().luot(p)
        p, ai = self.bat(), Ai(khach=KhachGia(("tool_use", [goi("ghi_hoa_don", hd(tong_thanh_toan=17_000))])))
        while not p["xong"]:
            doc.buoc_tiep(p, ai)
        self.assertEqual([x["ma"] for x in doc.ket_qua(p)[0]["xem"]], ["so_hoc", "ai"])

    def test_dung_khi_qua_so_luot(self):
        k = KhachGia(*[("tool_use", [goi("ghi_hoa_don", hd(tong_so_hoa_don=9))])] * 20)
        p = self.chay(self.bat(), k)
        self.assertEqual(len(k.gui), doc.SO_LUOT_TOI_DA)
        self.assertIn("ai", [x["ma"] for x in doc.ket_qua(p)[0]["xem"]])

    def test_luoc_do_cong_cu_chat(self):
        def di(s):
            if s.get("type") == "object":
                self.assertFalse(s["additionalProperties"])
                self.assertEqual(set(s["required"]), set(s["properties"]))
                for c in s["properties"].values():
                    di(c)
            if s.get("type") == "array":
                di(s["items"])
        for c in doc.CONG_CU:
            self.assertTrue(c["strict"])
            di(c["input_schema"])


if __name__ == "__main__":
    unittest.main()
