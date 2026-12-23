"""Tổng kết quý: chạy đúng đoạn mã tính trong trang bằng Node, so với số cộng tay."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

TRANG = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8")
MA = "\n".join(re.search(rf'<script id="{i}">(.*?)</script>', TRANG, re.S)[1] for i in ("tinh", "tinh-quy"))


def chay(bieu_thuc):
    kq = subprocess.run(["node", "-"], input=f"{MA}\nconsole.log(JSON.stringify({bieu_thuc}))",
                        capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(kq.stdout)


def dong(ngay, loai, so, da="", ten="Bên A", nhom=""):
    return {"ngay": ngay, "loai": loai, "ten": ten, "ma": "", "so": so, "da": da, "nhom": nhom}


@unittest.skipUnless(shutil.which("node"), "cần Node để chạy mã của trang")
class TongQuyTest(unittest.TestCase):
    def tong(self, rows, quy, nay):
        return chay(f'(()=>{{const{{ds,bo}}=khoanQuy({json.dumps(rows)});return{{bo,...tongQuy(ds,{quy},sang("{nay}"))}}}})()')

    def test_cong_theo_so_da_thu_da_tra(self):
        rows = [dong("2026-07-01", "Thu", 300, 300), dong("2026-09-30", "Thu", "200", "50"),
                dong("2026-08-15", "Chi", 120, 120, "Lương", "Lương"), dong("2026-10-01", "Thu", 999, 999),
                dong("2026-06-30", "Thu", 100, 100)]
        k = self.tong(rows, 2026 * 4 + 2, "2026-12-23")
        self.assertEqual((k["thu"], k["daThu"], k["chi"], k["daChi"], k["rong"]),
                         (500_000_000, 350_000_000, 120_000_000, 120_000_000, 230_000_000))
        self.assertTrue(k["xong"])
        self.assertEqual(k["truoc"]["daThu"], 100_000_000)
        self.assertEqual(len(k["thang"]), 6)
        self.assertEqual([t["rong"] for t in k["thang"] if t["cua"]], [300_000_000, -120_000_000, 50_000_000])
        self.assertEqual([x["con"] for x in k["no"]], [150_000_000])

    def test_dong_loi_khong_duoc_tinh(self):
        k = self.tong([dong("2026-07-01", "Thu", 10, 20), dong("", "Thu", 5), dong("2026-07-02", "Thu", 7, 7)],
                      2026 * 4 + 2, "2026-12-23")
        self.assertEqual((k["bo"], k["daThu"]), (2, 7_000_000))
        self.assertIsNone(k["truoc"])

    def test_quy_ket_thuc_dung_ngay(self):
        rows = [dong("2026-12-01", "Thu", 1, 1)]
        self.assertFalse(self.tong(rows, 2026 * 4 + 3, "2026-12-31")["xong"])
        self.assertTrue(self.tong(rows, 2026 * 4 + 3, "2027-01-01")["xong"])

    def test_mac_dinh_la_quy_da_ket_thuc_gan_nhat(self):
        rows = [dong(d, "Thu", 1, 1) for d in ("2026-05-01", "2026-08-01", "2026-12-01", "2027-02-01")]
        q = chay(f'(()=>{{const{{ds}}=khoanQuy({json.dumps(rows)});return[quyMacDinh(ds,sang("2026-12-23")),quyMacDinh(ds.slice(2),sang("2026-12-23"))]}})()')
        self.assertEqual(q, [2026 * 4 + 2, 2026 * 4 + 3])

    def test_vi_du_co_quy_truoc_va_khong_doi_du_bao(self):
        for nay in ("2026-12-23", "2027-01-01", "2027-03-31", "2027-05-10"):
            with self.subTest(nay):
                k = chay(f'(()=>{{const n=sang("{nay}"),v=viDu(n),l=viDuQuy(sang(v.start)),{{ds,bo}}=khoanQuy([...v.rows,...l]),f=x=>duBao(kiemTra({{...v,rows:x}}).dl).day.thap,q=quyMacDinh(ds,n);return{{bo,n:l.length,q,h:quyCua(n),t:tongQuy(ds,q,n),a:f(v.rows),b:f([...v.rows,...l.map((x,i)=>({{...x,id:"q"+i}}))])}}}})()')
                self.assertEqual((k["bo"], k["q"]), (0, k["h"] - 1))
                self.assertIsNotNone(k["t"]["truoc"])
                self.assertTrue(all(t["daThu"] > 0 and t["daChi"] > 0 for t in k["t"]["thang"]))
                self.assertEqual(k["a"], k["b"])


if __name__ == "__main__":
    unittest.main()
