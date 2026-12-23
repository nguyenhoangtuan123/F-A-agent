"""Trang trên Streamlit chỉ có các thư viện trong web/requirements.txt, nên code không được dùng gì ngoài đó."""
import ast
import json
import re
import sys
import threading
import unittest
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "web"))
import doc_hoa_don as doc  # noqa: E402

TEN_GOI = {"PIL": "pillow", "google": "google-genai"}


def gemini(cong: int) -> doc.Gemini:
    from google import genai

    return doc.Gemini(khach=genai.Client(api_key="gia", http_options={"base_url": f"http://127.0.0.1:{cong}", "timeout": 10_000}))


def phien() -> dict:
    return doc.bat_dau("a.pdf", "application/pdf", (GOC / "web/mau/1-thep.pdf").read_bytes(), [], "", date(2026, 12, 23))


class ThuVien(unittest.TestCase):
    def test_moi_thu_vien_deu_duoc_khai_bao(self):
        khai = {re.split(r"[=<>\[]", d)[0].strip().lower() for d in (GOC / "web/requirements.txt").read_text().splitlines() if d.strip()}
        rieng = set(sys.stdlib_module_names) | {p.stem for p in (GOC / "web").glob("*.py")} | {"dong_tien"}
        for tep in [*(GOC / "web").glob("*.py"), GOC / "dong_tien.py"]:
            for nut in ast.walk(ast.parse(tep.read_text(encoding="utf-8"))):
                ten = [a.name for a in nut.names] if isinstance(nut, ast.Import) else [nut.module] if isinstance(nut, ast.ImportFrom) else []
                for goi in {t.split(".")[0] for t in ten} - rieng:
                    self.assertIn(TEN_GOI.get(goi, goi).lower(), khai, f"{tep.name} dùng {goi}")

    def test_mat_mang_thi_bao_loi_de_hieu(self):
        with self.assertRaisesRegex(doc.LoiDoc, "Không kết nối được"):
            doc.buoc_tiep(phien(), gemini(9))  # cổng 9 không có máy chủ

    def test_goi_that_qua_thu_vien_gemini(self):
        """Máy chủ giả tại chỗ, còn thư viện Gemini là thật."""
        class May(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                tra = json.dumps({"candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [{"text": "Không có hóa đơn nào."}]}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(tra)))
                self.end_headers()
                self.wfile.write(tra)

            def log_message(self, *a):
                pass

        may = HTTPServer(("127.0.0.1", 0), May)
        threading.Thread(target=may.serve_forever, daemon=True).start()
        try:
            p = doc.buoc_tiep(phien(), gemini(may.server_port))
        finally:
            may.shutdown()
            may.server_close()
        self.assertEqual((p["xong"], p["tong_ket"]), (True, "Không có hóa đơn nào."))


if __name__ == "__main__":
    unittest.main()
