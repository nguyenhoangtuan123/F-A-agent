"""Regressions for defects found in the December 2026 health check."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import unittest

import pandas as pd

from agents import run_variance_analysis
from chatbot import FinanceDataChatbot
from data_engine import calculate_variances, filter_significant_variances
from epm import KEYS, apply_actuals, demo_plan, frame, from_frame, read_planning_file
from exports import csv_bytes

ROOT = Path(__file__).resolve().parents[1]


def ledger():
    # IT Ops: +50 and -20 (net over). HR: +10 and -60 (net under).
    rows = [(6, "IT Ops", "Facilities", 100, 150), (7, "IT Ops", "Training", 100, 80),
            (6, "HR", "Facilities", 100, 110), (7, "HR", "Training", 100, 40)]
    return calculate_variances(pd.DataFrame(
        [(2026, *row) for row in rows],
        columns=["fiscal_year", "period", "cost_center", "gl_account", "budget", "actual"]))


class CopilotTests(unittest.TestCase):
    def setUp(self):
        df = ledger()
        self.bot = FinanceDataChatbot(df, filter_significant_variances(df), df)

    def ask(self, question, *history):
        return self.bot.answer(question, use_llm=False,
                               chat_history=[{"role": "user", "content": q} for q in history]).message

    def test_entity_names_containing_it_do_not_inherit_filters(self):
        answer = self.ask("what is the total actual spend for Facilities", "total variance for HR in June")
        self.assertIn("$260", answer)
        self.assertNotIn("cost center", answer)
        self.assertIn("$230", self.ask("total actual spend across the year for IT Ops", "total variance for HR in June"))

    def test_real_followup_still_inherits_filters(self):
        self.assertIn("cost center = HR", self.ask("what about July?", "total variance for HR in June"))

    def test_group_status_uses_net_totals(self):
        over = self.ask("which department is over budget")
        self.assertIn("IT Ops", over)
        self.assertIn("$30", over)
        self.assertNotIn("| HR", over)
        under = self.ask("which departments are under budget?")
        self.assertIn("| HR", under)
        self.assertNotIn("| IT Ops", under)

    def test_group_status_followup_reevaluates_the_new_period(self):
        june = self.ask("what about June?", "which department is over budget")
        self.assertIn("2 of 2 groups are over budget", june)
        july = self.ask("what about July?", "which department is over budget")
        self.assertIn("0 of 2 groups are over budget", july)

    def test_plain_month_comparison_and_trend_order(self):
        answer = self.ask("compare June and July")
        self.assertIn("June (P06) actual: $260", answer)
        self.assertIn("July (P07) actual: $120", answer)
        trend = self.ask("show monthly trend")
        self.assertLess(trend.index("P06"), trend.index("P07"))


class PlanningInputTests(unittest.TestCase):
    def test_downloaded_actuals_template_can_be_uploaded(self):
        plan = demo_plan()
        template = frame(plan)[[*KEYS, "actual"]]
        july = template.period == "2026-07"
        template.loc[july, "actual"] = 100.0
        updated = apply_actuals(plan, read_planning_file(csv_bytes(template), "actuals.csv"), "2026-07")
        actuals = {r["actual_cents"] for r in updated["rows"] if r["period"] == "2026-07"}
        self.assertEqual(actuals, {10_000})
        self.assertTrue(all(r["actual_cents"] is None for r in updated["rows"] if r["period"] > "2026-07"))

    def test_blank_does_not_erase_and_future_amount_is_rejected(self):
        plan = demo_plan()
        template = frame(plan)[[*KEYS, "actual"]]
        blank = template.assign(actual=float("nan"))
        self.assertEqual(apply_actuals(plan, blank, "2026-06")["rows"], plan["rows"])
        template.loc[template.period == "2026-08", "actual"] = 1.0
        with self.assertRaisesRegex(ValueError, "beyond the cutoff"):
            apply_actuals(plan, template, "2026-07")

    def test_excel_first_of_month_dates_are_periods(self):
        plan = demo_plan()
        table = frame(plan)
        table["period"] = pd.to_datetime(table.period + "-01")
        buffer = BytesIO()
        table.to_excel(buffer, index=False)
        parsed = read_planning_file(buffer.getvalue(), "plan.xlsx")
        restored = from_frame(parsed, plan["name"], plan["start"], plan["months"], plan["closed_through"], plan["currency"])
        self.assertEqual(restored["rows"], plan["rows"])


class ReportingTests(unittest.TestCase):
    def test_zero_variance_is_neutral(self):
        df = calculate_variances(ledger().assign(actual=100.0))
        brief = run_variance_analysis(df, use_llm=False).executive_markdown
        self.assertIn("net neutral variance", brief)
        self.assertNotIn("unfavorable", brief)

    def test_repository_check_reads_utf8_under_any_locale(self):
        result = subprocess.run([sys.executable, "-X", "utf8=0", "scripts/check_repository.py", "--source-only"],
                                cwd=ROOT, capture_output=True, text=True, errors="replace")
        self.assertNotIn("UnicodeDecodeError", result.stderr)


if __name__ == "__main__":
    unittest.main()
