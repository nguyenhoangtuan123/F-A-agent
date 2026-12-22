"""Vietnamese display: coverage of pages and answers, with calculations left unchanged."""
from io import BytesIO
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import openpyxl
import pandas as pd
from streamlit.testing.v1 import AppTest
from tests.streamlit_helpers import stateful_tabs

import i18n
from agents import run_variance_analysis
from chatbot import FinanceDataChatbot
from data_engine import filter_significant_variances, generate_synthetic_budget_actuals, load_budget_actuals_csv
from epm import demo_plan, read_planning_file
from exports import workbook_bytes
from planning_chatbot import PlanningChatbot

# English function words that are not also Vietnamese words or part of the demo names.
ENGLISH = re.compile(r"\b(the|across|and|from|with|for|is|are|this|not|none|that|of|at|or|has|was|were|before|after)\b", re.I)


def english_left(text):
    text = re.sub(r"<style.*?</style>|<[^>]+>|`[^`]*`", " ", text, flags=re.DOTALL)
    return [line for line in text.splitlines() if ENGLISH.search(line)]


PAGES = ["Kế hoạch", "Ngân sách", "Dự báo", "Yếu tố kinh doanh", "Dòng tiền", "Duyệt kế hoạch", "Hướng dẫn"]


class Vietnamese(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"FPA_I18N_DEBUG": "1", "FPA_LANGUAGE": "vi"})
        env.start(); self.addCleanup(env.stop)
        i18n.missing.clear()

    def force(self):
        token = i18n._forced.set("vi")
        self.addCleanup(i18n._forced.reset, token)

    def assert_translated(self, allowed=r"$^"):
        left = sorted(text for text in i18n.missing if not re.fullmatch(allowed, text))
        self.maxDiff = None
        self.assertEqual(left, [], "Untranslated text; add it to locales/vi.txt")


class PageTests(Vietnamese):
    # Names from the demo data, version names and punctuation-only fragments are not translated.
    ALLOWED = r"Service business|operating plan|SGD|USD|FY2026|\*\*Service business|SGD\*\*|Marketing|2026, 10, Marketing.*|`[^`]* / [^`]*`: [^A-Za-z]*"

    def setUp(self):
        super().setUp()
        transport = stateful_tabs(); transport.start(); self.addCleanup(transport.stop)
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, {"FPA_DATABASE_PATH": str(Path(temp.name) / "plan.sqlite3")})
        env.start(); self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=30).run()

    def clean(self):
        self.assertEqual([e.value for e in self.app.exception], [])
        shown = [e.value for kind in ("markdown", "caption", "info", "warning", "error", "success", "title", "header", "subheader")
                 for e in getattr(self.app, kind)]
        shown += [e.label for kind in ("button", "metric", "selectbox", "multiselect", "text_input", "number_input", "expander", "tabs")
                  for e in getattr(self.app, kind)]
        self.assertEqual([line for text in shown for line in english_left(str(text))], [])

    def test_reporting_pages(self):
        self.clean()
        for page in ["Chi tiết sổ", "Rà soát & xuất file", "Báo cáo quản trị", "Tổng quan"]:
            self.app.session_state["report_navigation"] = page
            self.app.run(); self.clean()
        self.app.button(key="chat_suggestion_1").click().run(); self.clean()
        self.assertIn("Đây là các khoản vượt ngân sách lớn nhất", self.app.chat_message[1].markdown[0].value)
        self.assert_translated(self.ALLOWED)

    def test_planning_pages(self):
        self.app.session_state["main_navigation"] = "Kế hoạch"
        self.app.run()
        self.app.button(key="epm_create_demo").click().run(); self.clean()
        for page in PAGES:
            self.app.session_state["main_navigation"] = page
            self.app.run(); self.clean()
        self.app.session_state["main_navigation"] = "Kế hoạch"
        self.app.run()
        self.app.chat_input(key="epm_chat_input").set_value("nếu tăng ngân sách Marketing 8% trong tháng 10/2026 thì sao?").run()
        self.clean()
        self.assertTrue(any("Xem lại thay đổi đề xuất" in m.value for m in self.app.markdown))
        self.app.button(key="epm_apply_proposal").click().run(); self.clean()
        saved = self.app.session_state["epm_record"]["plan"]["rows"]
        self.assertEqual([r["budget_cents"] for r in saved if r["account"] == "Marketing" and r["period"] == "2026-10"], [1684800])
        self.assert_translated(self.ALLOWED)

    def test_switch_to_english(self):
        self.app.selectbox(key="language").set_value("en").run()
        self.assertEqual([e.value for e in self.app.exception], [])
        self.assertIn("Reporting", [tab.label for tab in self.app.tabs])


class AnswerTests(Vietnamese):
    def test_answers_keep_every_number(self):
        df = generate_synthetic_budget_actuals(seed=42)
        flagged = filter_significant_variances(df)
        ledger = FinanceDataChatbot(df, flagged, df, default_source="raw")
        plan = PlanningChatbot(demo_plan())
        answers = [ledger.answer(q, use_llm=False).message for q in [
            "xin chào", "hướng dẫn sử dụng", "file tải lên cần những cột nào?", "tổng chi phí phòng Finance tháng 3",
            "tổng ngân sách quý 2", "phòng nào vượt ngân sách?", "tài khoản nào dưới ngân sách tháng 6", "phòng nào chi nhiều nhất?",
            "tháng nào chi ít nhất?", "5 khoản tiết kiệm lớn nhất", "5 chênh lệch lớn nhất tháng 12", "so sánh tháng 1 và tháng 3",
            "so sánh ngân sách và thực tế theo tài khoản", "xu hướng theo tháng", "tại sao IT Ops vượt ngân sách?",
            "tóm tắt tình hình tài chính tháng 6", "tóm tắt tình hình tài chính", "rủi ro và hành động cần làm là gì", "khoản nào bất thường",
            "liệt kê dữ liệu HR tháng 3", "chi phí Finance và Marketing", "tổng chi phí năm 2025",
            "xuất chi phí tháng 3 ra Excel", "so sánh tháng 1 và tháng 3 ra Excel", "xuất phân tích nguyên nhân ra Excel",
            "total spend for Nowhere", "who approved this invoice?", "what is the weather?", "period 15 variance"]]
        answers += [plan.answer(q).message for q in [
            "trợ giúp", "tóm tắt kế hoạch", "ngân sách năm 2026", "dự báo quý 3/2026", "dòng tiền", "nhân sự", "giả định",
            "chênh lệch lớn nhất", "độ chính xác dự báo", "đầu tư tài sản", "chi phí Marketing năm 2027", "lợi nhuận năm 2027",
            "nếu tăng ngân sách Marketing 8% trong tháng 10/2026 thì sao?", "giảm chi phí Marketing 5% trong quý 4/2026",
            "tăng dự báo Payroll 5%", "tăng ngân sách Marketing 5% trong tháng 1/2026", "ngân sách năm 2035"]]
        answers.append(run_variance_analysis(flagged, use_llm=False).executive_markdown)
        self.force()
        number = r"\d(?:[\d,]*\d)?(?:\.\d+)?"
        for answer in answers:
            shown = i18n.tr(answer)
            money = re.findall(r"(?:\$|SGD )-?" + number, answer)
            with self.subTest(answer[:80]):
                self.assertEqual(english_left(shown), [])
                self.assertTrue(set(money) <= set(re.findall(r"(?:\$|SGD )-?" + number, shown)))
        self.assert_translated(PageTests.ALLOWED)

    def test_workbook_headers_and_names(self):
        self.force()
        data = pd.DataFrame({"cost_center": ["Finance"], "gl_account": ["Payroll"], "budget": [1.5], "variance_direction": ["Favorable"]})
        sheet = openpyxl.load_workbook(BytesIO(workbook_bytes({"Ledger Detail": data}))).worksheets[0]
        self.assertEqual(sheet.title, "Chi tiết sổ")
        self.assertEqual([[c.value for c in row] for row in sheet], [
            ["Phòng ban", "Tài khoản", "Ngân sách", "Chiều chênh lệch"], ["Finance", "Payroll", 1.5, "Có lợi"]])

    def test_vietnamese_upload_headers(self):
        ledger = load_budget_actuals_csv(BytesIO("Năm tài chính,Kỳ,Phòng ban,Tài khoản,Ngân sách,Thực tế\n2026,1,Kế toán,Lương,100,110\n".encode()))
        self.assertEqual(ledger.loc[0, ["cost_center", "gl_account", "variance"]].tolist(), ["Kế toán", "Lương", 10])
        extra = load_budget_actuals_csv(BytesIO(b"fiscal_year,period,cost_center,department,gl_account,budget,actual\n2026,1,A,B,C,1,2\n"))
        self.assertEqual(extra.cost_center[0], "A")
        plan = read_planning_file("Kỳ,Phòng ban,Tài khoản,Phân loại,Ngân sách,Thực tế,Dự báo\n2026-01,A,B,Opex,1,,1\n".encode(), "p.csv")
        self.assertEqual(list(plan), ["period", "department", "account", "category", "budget", "actual", "forecast"])


if __name__ == "__main__":
    unittest.main()
