"""Vietnamese questions, spreadsheet encodings, spend ranking, and PDF glyphs."""
from datetime import date
from io import BytesIO
import unittest

from chatbot import FinanceDataChatbot
from data_engine import (COST_CENTERS, GL_ACCOUNTS, filter_significant_variances,
                         generate_synthetic_budget_actuals, load_budget_actuals_csv)
from epm import demo_plan, read_planning_file
from planning_chatbot import PlanningChatbot
from vietnamese import is_vietnamese, read_ledger_question


def ledger_reading(question):
    return read_ledger_question(question, COST_CENTERS, GL_ACCOUNTS)


class LedgerQuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = generate_synthetic_budget_actuals(fiscal_year=2026, seed=42)
        cls.bot = FinanceDataChatbot(cls.df, filter_significant_variances(cls.df), cls.df, default_source="raw")

    def ask(self, question, *history):
        return self.bot.answer(question, use_llm=False,
                               chat_history=[{"role": "user", "content": q} for q in history])

    def total(self, **filters):
        rows = self.df
        for column, values in filters.items():
            rows = rows[rows[column].isin(values)]
        return f"${rows.actual.sum():,.0f}"

    def test_totals_match_the_requested_scope(self):
        cases = {
            "tổng chi phí phòng Finance": dict(cost_center=["Finance"]),
            "tong chi phi phong Finance thang 3": dict(cost_center=["Finance"], period=[3]),
            "Phòng Tài chính đã chi bao nhiêu trong quý 1?": dict(cost_center=["Finance"], period=[1, 2, 3]),
            "tổng chi phí từ tháng 1 đến tháng 3": dict(period=[1, 2, 3]),
            "chi phí lương của HR quý 2": dict(cost_center=["HR"], gl_account=["Payroll"], period=[4, 5, 6]),
            "chi phí Marketing Campaigns": dict(gl_account=["Marketing Campaigns"]),
            "tháng sáu chi bao nhiêu": dict(period=[6]),
        }
        for question, filters in cases.items():
            with self.subTest(question):
                self.assertIn(self.total(**filters), self.ask(question).message)

    def test_unknown_or_negated_scope_never_becomes_a_company_total(self):
        for question in ["tổng chi phí phòng Kho vận", "tổng chi phí trừ phòng Finance", "tổng chi phí không có Finance",
                         "phòng nào không vượt ngân sách", "chi phí từ tháng 3 đến nay", "tháng sau chi bao nhiêu",
                         "doanh thu tháng 3", "xóa dữ liệu tháng 3"]:
            with self.subTest(question):
                self.assertIsNone(ledger_reading(question).question)
                self.assertNotIn("$", self.ask(question).message)

    def test_followups_and_export(self):
        first = "phòng nào vượt ngân sách?"
        self.assertIn("3 of 5 groups are over budget", self.ask(first).message)
        self.assertIn("2 of 5 groups are over budget", self.ask("còn tháng 6 thì sao?", first).message)
        self.assertTrue(self.ask("xuất kết quả đó ra Excel", "tổng chi phí phòng Finance").export_bytes)

    def test_spend_ranking(self):
        totals = self.df.groupby("cost_center").actual.sum()
        for question in ["phòng nào chi nhiều nhất?", "which department spends the most?"]:
            self.assertIn(f"**{totals.idxmax()}** has the highest", self.ask(question).message)
        self.assertIn(f"**{totals.idxmin()}** has the lowest", self.ask("phòng nào chi ít nhất?").message)
        june = self.df[self.df.period == 6].groupby("cost_center").actual.sum()
        self.assertIn(f"**{june.idxmax()}** has the highest", self.ask("what about June?", "which department spends the most?").message)

    def test_accented_names_and_english_questions(self):
        df = self.df.copy()
        df["cost_center"] = df.cost_center.replace({"Finance": "Kế toán", "HR": "Kê toán"})
        bot = FinanceDataChatbot(df, df, df, default_source="raw")
        expected = f"${df[df.cost_center == 'Kế toán'].actual.sum():,.0f}"
        for question in ["tổng chi phí Kế toán", "total actual spend for Kế toán"]:
            self.assertIn(expected, bot.answer(question, use_llm=False).message)
        self.assertFalse(is_vietnamese("total actual spend for Kế toán", ["Kế toán"]))
        self.assertFalse(is_vietnamese("Café budget in June"))


class PlanningQuestionTests(unittest.TestCase):
    def setUp(self):
        self.bot = PlanningChatbot(demo_plan(), today=date(2026, 12, 22))

    def test_reports_match_english(self):
        for vietnamese, english in [("ngân sách năm 2026", "show budget for 2026"), ("dự báo quý 3/2026", "show forecast for Q3 2026"),
                                    ("dòng tiền", "show cash"), ("doanh thu năm 2027", "show revenue for 2027")]:
            with self.subTest(vietnamese):
                answer = self.bot.answer(vietnamese)
                self.assertTrue(answer.message.endswith(self.bot.answer(english).message))
                self.assertIsNotNone(answer.table)

    def test_what_if_is_a_preview_with_the_requested_values(self):
        answer = self.bot.answer("nếu tăng ngân sách Marketing 8% trong tháng 1/2027 thì sao?")
        self.assertIsNotNone(answer.proposal)
        self.assertEqual(answer.table[["period", "field", "before", "after"]].values.tolist(), [["2027-01", "budget", 15000, 16200]])
        lower = self.bot.answer("Giảm chi phí Marketing 5,5% tháng sau")
        self.assertEqual(set(lower.table.period), {"2027-01"})
        self.assertTrue((lower.table.change < 0).all())
        for question in ["tăng ngân sách phòng Kho 8%", "xóa kế hoạch", "duyệt kế hoạch"]:
            self.assertIsNone(self.bot.answer(question).proposal)


class FileTests(unittest.TestCase):
    CSV = "fiscal_year,period,cost_center,gl_account,budget,actual\n2026,1,Kế toán,Đào tạo,100,110\n2026,1,NA,Travel,5,6\n"

    def test_ledger_encodings_and_na_name(self):
        for encoding in ["utf-8", "utf-8-sig", "utf-16"]:
            df = load_budget_actuals_csv(BytesIO(self.CSV.encode(encoding)))
            self.assertEqual(set(df.cost_center), {"Kế toán", "NA"})
        self.assertEqual(len(load_budget_actuals_csv(BytesIO(self.CSV.replace(",", "\t").encode("utf-16")))), 2)
        with self.assertRaisesRegex(ValueError, "CSV UTF-8"):
            load_budget_actuals_csv(BytesIO("a,b\ncaf\xe9,1\n".encode("cp1252")))

    def test_planning_placeholders_stay_blank_only_for_amounts(self):
        df = read_planning_file(b"period,department,account,actual\n2026-01,NA,Travel,N/A\n", "p.csv")
        self.assertEqual(df.department[0], "NA")
        self.assertTrue(df.actual.isna()[0])


if __name__ == "__main__":
    unittest.main()
