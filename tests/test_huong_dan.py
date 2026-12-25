"""Hướng dẫn trong trang phải chỉ vào phần tử và nhắc tên nút có thật."""
import re
import unittest
from pathlib import Path

TRANG = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8")
DOAN = TRANG.split("/* ---- hướng dẫn ---- */")[1].split("/* ---- mở trang ---- */")[0]
CON_LAI = TRANG.replace(DOAN, "")
BUOC = dict(re.findall(r'^  (\w+):\["\w*",(".*?"|NAP),', DOAN, re.M))


class HuongDanTest(unittest.TestCase):
    def test_moi_buoc_chi_vao_phan_tu_co_that(self):
        self.assertEqual(len(BUOC), 14)
        for ten, chon in BUOC.items():
            if chon != "NAP":
                with self.subTest(ten):
                    self.assertIn(f'id="{chon.strip(chr(34))[1:]}"', CON_LAI)
        self.assertIn("data-nap>Nạp file</button>", CON_LAI)

    def test_khong_co_hai_ham_trung_ten(self):
        """Hàm khai báo sau đè hàm trước: trang vẫn tải bình thường nhưng nút bấm hỏng."""
        ten = re.findall(r"(?:^|[;}]|\*/)\s*(?:async )?function (\w+)\(", TRANG, re.M)
        self.assertGreater(len(ten), 30)
        self.assertEqual(sorted({t for t in ten if ten.count(t) > 1}), [])

    def test_moi_viec_dung_buoc_da_khai_bao(self):
        ds = re.findall(r'^  \["[^"]+",\[([^\]]+)\],\[', DOAN, re.M)
        self.assertEqual(len(ds), 7)
        for v in ds + re.findall(r"batChi\(\[([^\]]+)\]", DOAN):
            for k in re.findall(r'"(\w+)"', v):
                self.assertIn(k, BUOC)

    def test_ten_nut_trong_loi_huong_dan_co_that(self):
        ten = set(re.findall(r"<b>([^<$]+)</b>", DOAN))
        self.assertGreater(len(ten), 8)
        for t in ten:
            with self.subTest(t):
                self.assertIn(t, CON_LAI)


if __name__ == "__main__":
    unittest.main()
