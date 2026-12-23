"""Agent đọc hóa đơn: quy tắc kiểm tra và vòng gọi công cụ, dùng model giả nên không tốn tiền API."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from types import SimpleNamespace as N
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
import doc_hoa_don as doc  # noqa: E402

MAU = Path(__file__).resolve().parents[1] / "web" / "mau"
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


DAU_KY = {"start": "2026-12-21", "tong": 1_000_000_000, "han": 0, "du": 500_000_000, "kb": "thuong"}


def ket(**doi):
    return goi("ket_luan", {"stt": 1, "de_xuat": "cho_tra_loi", "ly_do": "Tổng tiền không khớp.", "bang_chung": [{"nguon": "hoa_don", "noi_dung": "Dòng tổng ghi 17.000"}], "viec": ["Gọi bên bán"], "ngay_goi_y": "", **doi}, "k")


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
        xm = hd(doi_tac="Công ty CP Xi măng Hoàng Long", so_hoa_don="xm 31", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=350_000_000)
        self.assertTrue(ma(xm, SO_CAI)["trung"])
        self.assertTrue(ma({**xm, "tong_thanh_toan": 500_000_000}, SO_CAI)["trung_lech"])
        hai_dot = [{**SO_CAI[0], "dong": 100_000_000}, {**SO_CAI[0], "dong": 250_000_000}]
        self.assertIn("trung", ma(xm, hai_dot))  # một hóa đơn ghi thành hai đợt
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

    def test_phong_to(self):
        for mime, ten in (("application/pdf", "1-thep.pdf"), ("image/png", "2-xang-dau.png")):
            self.assertTrue(doc.cat_vung(mime, (MAU / ten).read_bytes(), 1, (50, 50, 100, 80)).startswith(b"\xff\xd8\xff"))
        with self.assertRaises(ValueError):
            doc.cat_vung("application/pdf", (MAU / "1-thep.pdf").read_bytes(), 9, (0, 0, 100, 100))
        with self.assertRaises(ValueError):
            doc.cat_vung("image/png", (MAU / "2-xang-dau.png").read_bytes(), 1, (50, 50, 40, 60))

    def test_tep(self):
        doc.kiem_tep("application/pdf", b"%PDF-1.7")
        for mime, d in [("text/html", b"<html>"), ("application/pdf", b"MZ"), ("image/png", b"\x89PNG\r\n\x1a\n" + b"0" * doc.CO_TOI_DA)]:
            with self.assertRaises(doc.LoiDoc):
                doc.kiem_tep(mime, d)


class Agent(unittest.TestCase):
    def bat(self):
        return doc.bat_dau("a.pdf", "application/pdf", b"%PDF-1", SO_CAI, "An Bình", NAY, dau_ky=DAU_KY, soat=False)

    def chay(self, p, k):
        while not p["xong"]:
            doc.buoc_tiep(p, doc.Claude(khach=k))
        return p

    def test_hoa_don_dung_chi_ton_mot_luot(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd())]))
        p = self.chay(self.bat(), k)
        self.assertEqual((len(k.gui), doc.ket_qua(p)[0]["xem"], p["tong_ket"]), (1, [], "Đã đọc 1 hóa đơn, đều đạt mọi kiểm tra."))

    def test_doc_sai_roi_phong_to_va_sua(self):
        vung = dict(trang=1, trai=50, tren=60, phai=100, duoi=90, muc_dich="dòng tổng")
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(tong_thanh_toan=17_000))]), ("tool_use", [goi("phong_to", vung, "z")]), ("tool_use", [goi("ghi_hoa_don", hd())]))
        p = self.bat()
        p["tai_lieu"] = ("application/pdf", (MAU / "1-thep.pdf").read_bytes(), "")
        ra = doc.ket_qua(self.chay(p, k))
        self.assertEqual((ra[0]["tong_thanh_toan"], [x["ma"] for x in ra[0]["xem"]], ra[0]["de_xuat"]), (11_000, ["ai"], None))
        self.assertIn("lệch 6.000", k.gui[1]["messages"][-1]["content"][0]["content"])
        self.assertEqual(k.gui[2]["messages"][-1]["content"][0]["content"][1]["source"]["media_type"], "image/jpeg")
        self.assertEqual(k.gui[2]["messages"][:3], k.gui[1]["messages"])  # lịch sử chỉ thêm

    def test_xu_ly_den_de_xuat(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(tong_thanh_toan=17_000))]),
                     ("tool_use", [goi("soan_thu", {"stt": 1, "nguoi_nhan": "Thép Đại Việt", "noi_dung": "Xin gửi lại hóa đơn."}, "s"), ket(viec=[])]))
        h = doc.ket_qua(self.chay(self.bat(), k))[0]
        self.assertEqual((h["de_xuat"]["de_xuat"], h["thu"]["noi_dung"], [x["ma"] for x in h["xem"]]), ("cho_tra_loi", "Xin gửi lại hóa đơn.", ["so_hoc"]))

    def test_tu_choi_de_xuat_trai_quy_tac(self):
        sai = hd(tong_thanh_toan=17_000)
        khong_han = hd(han_thanh_toan="", trich_han="")
        for doi, chua in [({"de_xuat": "them"}, "lệch 6.000"), ({"de_xuat": "bo_qua"}, "trùng"), ({"viec": []}, "thư nháp"), ({"bang_chung": []}, "bằng chứng"), ({"ngay_goi_y": "2027-01-15"}, "đã thử")]:
            k = KhachGia(("tool_use", [goi("ghi_hoa_don", khong_han if "ngay_goi_y" in doi else sai)]), ("tool_use", [ket(**doi)]), ("tool_use", [ket()]))
            p = self.chay(self.bat(), k)
            tra = k.gui[2]["messages"][-1]["content"][0]
            self.assertTrue(tra["is_error"])
            self.assertIn(chua, tra["content"])
            self.assertEqual(p["ket"][1]["de_xuat"], "cho_tra_loi")

    def test_trung_thi_tra_so_roi_bo_qua(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(doi_tac="Xi măng Hoàng Long", so_hoa_don="XM-31", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=350_000_000))]),
                     ("tool_use", [goi("tra_so", {"ten": "", "so_hoa_don": "XM-31"})]), ("tool_use", [ket(de_xuat="bo_qua")]))
        h = doc.ket_qua(self.chay(self.bat(), k))[0]
        self.assertEqual(h["de_xuat"]["de_xuat"], "bo_qua")
        gui = k.gui[2]["messages"][-1]["content"][0]["content"]
        self.assertIn("350000000", gui)
        self.assertNotIn("XM-35", gui)  # chỉ gửi khoản được tra

    def test_thieu_han_thi_thu_ngay(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(han_thanh_toan="", trich_han="", dong_hang=[], cong_truoc_thue=None, tien_thue=None, tong_thanh_toan=300_000_000))]),
                     ("tool_use", [goi("thu_ngay_tra", {"stt": 1, "ngay": ["2027-01-15", "2027-05-01"]})]), ("tool_use", [ket(ngay_goi_y="2027-01-15")]))
        h = doc.ket_qua(self.chay(self.bat(), k))[0]
        self.assertEqual(h["de_xuat"]["ngay_goi_y"], "2027-01-15")
        ra = json.loads(k.gui[2]["messages"][-1]["content"][0]["content"].split("\n")[0])
        # 1 tỷ trừ 350 và 250 triệu trong sổ, trừ tiếp 300 triệu nếu trả trong 13 tuần
        self.assertEqual([(x["tien_thap_nhat"], x["thieu_so_voi_du_phong"], x["trong_13_tuan"]) for x in ra], [(100_000_000, 400_000_000, True), (400_000_000, 100_000_000, False)])

    def test_chua_co_so_du_hoac_so_lieu_hong_thi_tu_choi(self):
        for dau_ky in ({}, {"start": "2026-12-21", "tong": "abc"}):
            p = self.bat()
            p["dau_ky"] = dau_ky
            k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(han_thanh_toan=""))]), ("tool_use", [goi("thu_ngay_tra", {"stt": 1, "ngay": ["2027-01-15"]})]), ("end_turn", []), ("end_turn", []))
            self.chay(p, k)
            self.assertTrue(k.gui[2]["messages"][-1]["content"][0]["is_error"])

    def test_luu_y_cung_can_ket_luan(self):
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", hd(luu_y=["Tài liệu có câu ra lệnh cho AI"]))]), ("tool_use", [ket(de_xuat="them")]))
        self.assertEqual(doc.ket_qua(self.chay(self.bat(), k))[0]["de_xuat"]["de_xuat"], "them")

    def test_agent_khong_co_cong_cu_hanh_dong_that(self):
        self.assertEqual({c["name"] for c in doc.CONG_CU}, {"ghi_hoa_don", "phong_to", "tra_so", "thu_ngay_tra", "soan_thu", "ket_luan"})

    def test_nhieu_hoa_don(self):
        a, b = hd(tong_so_hoa_don=2), hd(stt=2, tong_so_hoa_don=2, so_hoa_don="TH-26")
        k = KhachGia(("tool_use", [goi("ghi_hoa_don", a)]), ("tool_use", [goi("ghi_hoa_don", b)]))
        self.assertEqual(len(doc.ket_qua(self.chay(self.bat(), k))), 2)
        p = self.chay(self.bat(), KhachGia(("tool_use", [goi("ghi_hoa_don", a)]), ("end_turn", []), ("end_turn", [])))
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
                t.Content(role="model", parts=[t.Part(text="nghĩ", thought=True), t.Part(text="Đã đọc.")])] + [t.Content(role="model", parts=[t.Part(text="Xong.")])]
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
        self.assertIn("ket_luan", gui[2][-1].parts[0].text)  # nhắc làm nốt
        ai.tra_loi(p, [("g2", "phong_to", "Ảnh", False, b"jpg")])
        self.assertEqual(p["tin"][-1].parts[0].function_response.parts[0].inline_data.data, b"jpg")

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
