"""Bản tiếng Anh: chạy lớp dịch của trang bằng Node, kiểm tra chữ, số và thư."""
import json
import re
import shutil
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path

TRANG = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8")
MA = "\n".join(re.search(rf'<script id="{i}">(.*?)</script>', TRANG, re.S)[1] for i in ("tinh", "tieng-anh"))
CHU_VIET = re.compile("[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)


def chay(than, **bien):
    khai = "".join(f"const {k}={json.dumps(v)};" for k, v in bien.items())
    kq = subprocess.run(["node", "-"], input=f"{MA}\n{khai}NN='en';console.log(JSON.stringify((()=>{{{than}}})()))",
                        capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(kq.stdout)


class LayChu(HTMLParser):
    def __init__(self):
        super().__init__()
        self.bo, self.chu = 0, []

    def handle_starttag(self, tag, attrs):
        self.bo += tag in ("script", "style")
        self.chu += [v for k, v in attrs if v and k in ("aria-label", "title", "placeholder", "alt", "data-ten")]

    def handle_endtag(self, tag):
        self.bo -= tag in ("script", "style")

    def handle_data(self, data):
        if not self.bo and data.strip():
            self.chu.append(data)


@unittest.skipUnless(shutil.which("node"), "cần Node để chạy mã của trang")
class TiengAnhTest(unittest.TestCase):
    def test_moi_chu_co_dinh_deu_co_ban_dich(self):
        p = LayChu()
        p.feed(TRANG[TRANG.index("<body"):])
        ds = [c for c in p.chu if CHU_VIET.search(c)]
        self.assertGreater(len(ds), 100)
        con = [a for a, b in zip(ds, chay("return ds.map(x=>dich(x))", ds=ds)) if CHU_VIET.search(b)]
        self.assertEqual(con, [])

    def test_cau_ghep_so_va_ten(self):
        vao = ["Tuần 7 thấp hơn mức dự phòng 395 million", "1 khoản chi chờ duyệt", "5 khoản chi chờ duyệt", "Quá hạn 38 ngày, HD-098",
               "PT-001, 18/12/2026, Chuyển khoản", "Đã xóa Thép Việt", "Quý 4/2026 (đang diễn ra)", "Tháng 10", "khách trả như thường lệ"]
        self.assertEqual(chay("return vao.map(x=>dich(x))", vao=vao), [
            "Week 7 is 395 million below the reserve", "1 payment awaiting approval", "5 payments awaiting approval", "38 days overdue, HD-098",
            "PT-001, 18/12/2026, Bank transfer", "Deleted Thép Việt", "Q4 2026 (in progress)", "October", "customers pay as usual"])

    def test_ten_khach_that_khong_bi_dich(self):
        k = chay("const a=dich('Lương nhân viên');batMau(true);return[a,dich('Lương nhân viên')]")
        self.assertEqual(k, ["Lương nhân viên", "Staff salaries"])

    def test_so_kieu_anh_va_so_da_luu(self):
        k = chay("return{hien:sv(1050500000),go:['1,200','1,200.5','1.5','1.200','abc'].map(soGo),luu:so('1.200'),viet:(NN='vi',[sv(1050500000),soGo('1.200'),soGo('1,5')])}")
        self.assertEqual(k["hien"], "1,050.5")
        self.assertEqual(k["go"], [1200, 1200.5, 1.5, 1.2, None])
        self.assertEqual(k["luu"], 1200)
        self.assertEqual(k["viet"], ["1.050,5", 1200, 1.5])

    def test_thu_nhac_tieng_anh(self):
        muc, thu = chay("return thuNhac({bd:100},{ngay:80,ma:'HD-1',con:5e7,ten:'Công ty X'},'Cty Y')")
        self.assertIn("The amount of VND 50 million for invoice HD-1 was due on", thu)
        self.assertTrue(thu.startswith("Dear Công ty X,") and thu.endswith("Cty Y"))

    def test_moi_cau_chat_co_tu_khoa_tieng_anh(self):
        khoa = json.loads(re.search(r"const KHOA_ANH=(\[.*?\]);", TRANG)[1])
        cau = re.search(r"const CAU=\[\n(.*?)\]\];\n", TRANG, re.S)[1]
        self.assertEqual(len(khoa), len(re.findall(r'^  \["', cau, re.M)))


if __name__ == "__main__":
    unittest.main()
