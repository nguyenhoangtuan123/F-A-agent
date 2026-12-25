"""Công nợ, duyệt chi, phiếu thu chi: chạy đúng đoạn mã trong trang bằng Node."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

TRANG = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8")
MA = "\n".join(re.search(rf'<script id="{i}">(.*?)</script>', TRANG, re.S)[1] for i in ("tinh", "tinh-quy", "tinh-no"))
NAY = "2026-12-24"


def chay(than, **bien):
    """Chạy thân hàm với các biến đã cho, trả về giá trị `return`."""
    khai = "".join(f"const {k}={json.dumps(v)};" for k, v in bien.items())
    kq = subprocess.run(["node", "-"], input=f'{MA}\n{khai}const nay=sang("{NAY}");console.log(JSON.stringify((()=>{{{than}}})()))',
                        capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(kq.stdout)


def dong(id, ngay, loai, so, da="", ten="Bên A", duyet=""):
    return {"id": id, "ngay": ngay, "loai": loai, "ten": ten, "ma": "", "so": so, "da": da, "tre": "", "nhom": "", "duyet": duyet}


def bo(*rows, tong=1000, han=100):
    return {"start": "2026-12-21", "tong": tong, "han": han, "du": 200, "rows": list(rows), "phieu": []}


@unittest.skipUnless(shutil.which("node"), "cần Node để chạy mã của trang")
class CongNoTest(unittest.TestCase):
    def test_gom_theo_doi_tac_va_tuoi_no(self):
        k = chay("return congNo(rows,'Thu',nay)", rows=[
            dong("a", "2026-12-24", "Thu", 10), dong("b", "2026-12-23", "Thu", 20, 5, "bên  a"),
            dong("c", "2026-11-24", "Thu", 30, "", "Bên B"), dong("d", "2026-11-23", "Thu", 40, "", "Bên B"),
            dong("e", "2026-11-01", "Thu", 50, 50), dong("f", "", "Thu", 60), dong("g", "2026-12-01", "Chi", 70)])
        self.assertEqual(k["tuoi"], [10e6, 45e6, 40e6])
        self.assertEqual((k["tong"], k["qua"]), (95e6, 85e6))
        self.assertEqual([(d["ten"], d["tong"], d["tre"]) for d in k["doi"]], [("Bên B", 70e6, 31), ("Bên A", 25e6, 1)])

    def test_hoan_tac_chi_khi_so_lieu_chua_doi_tiep(self):
        k = chay("const cu=JSON.stringify(s),sau={...s,rows:[]},xem={...sau,tuan:5,kb:'xau',ct:'Cty'};"
                 "return{xem:phanSo(xem)===phanSo(sau),sua:phanSo({...sau,du:350})===phanSo(sau),them:phanSo(s)===phanSo(sau),ve:luiVe(cu,xem)}",
                 s={**bo(dong("a", "2026-12-28", "Chi", 100)), "tuan": 0, "kb": "thuong", "ky": 4, "uu": [], "ct": ""})
        self.assertEqual((k["xem"], k["sua"], k["them"]), (True, False, False))
        self.assertEqual((len(k["ve"]["rows"]), k["ve"]["tuan"], k["ve"]["kb"], k["ve"]["ct"]), (1, 5, "xau", "Cty"))

    def test_khoan_tu_choi_khong_con_phai_tra(self):
        k = chay("const d=kiemTra({...s,rows:hieuLuc(s.rows)}).dl;return{no:congNo(s.rows,'Chi',nay).tong,con:d.khoan.map(x=>x.con),quy:congKhoan(khoanQuy(hieuLuc(s.rows)).ds)}",
                 s=bo(dong("a", "2026-12-28", "Chi", 100, 30, duyet="tuchoi"), dong("b", "2026-12-28", "Chi", 50)))
        self.assertEqual((k["no"], k["con"]), (50e6, [0, 50e6]))
        self.assertEqual((k["quy"]["chi"], k["quy"]["daChi"]), (80e6, 30e6))

    def test_cho_duyet_chi_lay_khoan_gan_han_chua_quyet(self):
        ids = chay("return choDuyet(rows,nay).map(r=>r.id)", rows=[
            dong("xa", "2027-01-24", "Chi", 1), dong("gan", "2027-01-23", "Chi", 1), dong("qua", "2026-12-01", "Chi", 1),
            dong("ok", "2026-12-25", "Chi", 1, duyet="duyet"), dong("tra", "2026-12-25", "Chi", 1, 1), dong("thu", "2026-12-25", "Thu", 1)])
        self.assertEqual(ids, ["qua", "gan"])


@unittest.skipUnless(shutil.which("node"), "cần Node để chạy mã của trang")
class PhieuTest(unittest.TestCase):
    def ghi(self, s, **p):
        return chay("const k=ghiPhieu(s,p,nay);return{k,s}", s=s, p={"id": "a", "tien": "40", "ngay": NAY, **p})

    def test_chua_duyet_thi_khong_ghi_chi(self):
        r = self.ghi(bo(dong("a", "2026-12-25", "Chi", 100)))
        self.assertIn("duyệt", r["k"]["loi"])
        self.assertEqual((r["s"]["tong"], r["s"]["phieu"]), (1000, []))

    def test_ghi_chi_mot_phan(self):
        r = self.ghi(bo(dong("a", "2026-12-25", "Chi", 100, 10, duyet="duyet")))
        self.assertEqual((r["s"]["tong"], r["s"]["rows"][0]["da"], r["s"]["phieu"][0]["so"]), (960, 50, "PC-001"))

    def test_so_du_cuoi_ky_khong_doi_khi_ghi_dung_han(self):
        k = chay("const c=()=>duBao(kiemTra(s).dl).tuan[12].cuoi,a=c();ghiPhieu(s,{id:'a',tien:40,ngay:'2026-12-24'},nay);ghiPhieu(s,{id:'b',tien:25.5,ngay:'2026-12-24'},nay);return[a,c()]",
                 s=bo(dong("a", "2026-12-28", "Chi", 100, duyet="duyet"), dong("b", "2026-12-29", "Thu", 70)))
        self.assertEqual(k[0], k[1])

    def test_phieu_truoc_ngay_bat_dau_khong_cong_lai(self):
        r = self.ghi(bo(dong("a", "2026-12-10", "Thu", 100)), ngay="2026-12-20")
        self.assertEqual((r["s"]["tong"], r["s"]["rows"][0]["da"], r["k"]["p"]["cong"]), (1000, 40, False))

    def test_tu_choi_so_sai(self):
        thu, chi = bo(dong("a", "2026-12-10", "Thu", 100)), bo(dong("a", "2026-12-25", "Chi", 2000, duyet="duyet"))
        for s, p in ((thu, {"tien": "101"}), (thu, {"tien": "0"}), (thu, {"tien": "abc"}), (thu, {"ngay": "2026-12-25"}),
                     (thu, {"ngay": "x"}), (chi, {"tien": "901"})):
            with self.subTest(p):
                r = self.ghi(s, **p)
                self.assertTrue(r["k"].get("loi"))
                self.assertEqual(r["s"], s)

    def test_huy_phieu_tra_lai_nhu_cu(self):
        for loai in ("Thu", "Chi"):
            s = bo(dong("a", "2026-12-25", loai, 100, 10, duyet="duyet"))
            k = chay("const k=ghiPhieu(s,{id:'a',tien:40,ngay:'2026-12-24'},nay);huyPhieu(s,k.p.id);return s", s=s)
            self.assertEqual(k, s)

    def test_sua_tien_dang_co_roi_huy_thi_khong_tru_hai_lan(self):
        k = chay("const k=ghiPhieu(s,{id:'a',tien:40,ngay:'2026-12-24'},nay);s.tong=500;chotPhieu(s);huyPhieu(s,k.p.id);return s.tong",
                 s=bo(dong("a", "2026-12-25", "Thu", 100)))
        self.assertEqual(k, 500)

    def test_khong_huy_phieu_thu_da_tieu(self):
        k = chay("const k=ghiPhieu(s,{id:'a',tien:40,ngay:'2026-12-24'},nay);s.tong=120;return[huyPhieu(s,k.p.id),s.phieu.length]",
                 s=bo(dong("a", "2026-12-25", "Thu", 100)))
        self.assertTrue(k[0]["loi"])
        self.assertEqual(k[1], 1)

    def test_quy_tinh_theo_ngay_tren_phieu(self):
        k = chay("ghiPhieu(s,{id:'a',tien:40,ngay:'2026-12-24'},nay);const{ds}=khoanQuy(s.rows,s.phieu);return[2,3].map(q=>tongQuy(ds,2026*4+q,nay))",
                 s=bo(dong("a", "2026-09-10", "Thu", 100, 10)))
        self.assertEqual([(q["daThu"], q["thu"], q["traThu"]) for q in k], [(10e6, 100e6, 50e6), (40e6, 0, 0)])
        self.assertEqual(k[0]["no"][0]["con"], 50e6)


@unittest.skipUnless(shutil.which("node"), "cần Node để chạy mã của trang")
class MocTraTest(unittest.TestCase):
    def test_so_ba_moc(self):
        k = chay("const d=kiemTra(s).dl;return mocTra(d,'thuong',s.rows[0],nay)",
                 s=bo(dong("a", "2026-12-30", "Chi", 800), dong("b", "2027-01-05", "Thu", 500)))
        self.assertEqual([(m["ten"], m["thap"], m["hut"]) for m in k],
                         [("Trả hôm nay", 100e6, 100e6), ("Trả đúng hạn", 100e6, 100e6), ("Hoãn 14 ngày", 600e6, 0)])

    def test_qua_han_va_ngoai_13_tuan(self):
        k = chay("const d=kiemTra(s).dl;return s.rows.map(r=>mocTra(d,'thuong',r,nay).map(m=>m.ten))",
                 s=bo(dong("a", "2026-12-01", "Chi", 1), dong("b", "2027-03-20", "Chi", 1), dong("c", "2027-06-01", "Chi", 1)))
        self.assertEqual(k, [["Trả hôm nay", "Hoãn 14 ngày"], ["Trả hôm nay", "Trả đúng hạn"], ["Trả hôm nay"]])


if __name__ == "__main__":
    unittest.main()
