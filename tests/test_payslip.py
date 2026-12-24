import os
import tempfile
import unittest

import fitz

import payslip


class PayslipTests(unittest.TestCase):
    def test_earnings_sum_equals_shown_and_net_deducts_pt(self):
        values = payslip.build_values({**payslip.DEFAULTS, "salary_shown": "1000"})
        salary = int(values["salary_earning"].replace(",", ""))
        bonus = int(values["bonus"].replace(",", ""))
        travel = int(values["travel"].replace(",", ""))
        self.assertEqual(salary + bonus + travel, 1000)
        self.assertEqual(values["professional_tax"], "200.00")
        self.assertEqual(values["net_pay"], "800.00")

    def test_earnings_and_deductions(self):
        values = payslip.build_values(
            {
                **payslip.DEFAULTS,
                "month": 2,
                "year": 2027,
                "salary_shown": "50000",
            }
        )
        self.assertEqual(values["month_line"], "Payslip For February'2027")
        self.assertEqual(values["salary_days"], "28")
        self.assertEqual(values["present_days"], "28")
        self.assertEqual(values["salary_earning"], "45,000")
        self.assertEqual(values["bonus"], "4,165")
        self.assertEqual(values["travel"], "835")
        self.assertEqual(values["gross_pay"], "50,000.00")
        self.assertEqual(values["professional_tax"], "200.00")
        self.assertEqual(values["deductions_total"], "200.00")
        self.assertEqual(values["net_pay"], "49800.00")

    def test_rejects_salary_below_professional_tax(self):
        with self.assertRaises(ValueError):
            payslip.build_values({**payslip.DEFAULTS, "salary_shown": "100"})

    def test_absent_deduction_reduces_net_pay(self):
        values = payslip.build_values(
            {**payslip.DEFAULTS, "salary_shown": "50000", "absent_deduction": "50"}
        )
        self.assertEqual(values["deductions_total"], "250.00")
        self.assertEqual(values["net_pay"], "49750.00")

    def test_absent_days_derived_from_deduction(self):
        values = payslip.build_values(
            {
                **payslip.DEFAULTS,
                "month": 12,
                "year": 2025,
                "salary_shown": "42000",
                "absent_deduction": "4062",
            }
        )
        self.assertEqual(values["salary_days"], "31")
        self.assertEqual(values["absent_days"], "3")
        self.assertEqual(values["present_days"], "28")
        self.assertEqual(values["gross_pay"], "42,000.00")
        self.assertEqual(values["deductions_total"], "4262.00")
        self.assertEqual(values["net_pay"], "37738.00")

    def test_deduction_amounts_share_right_edge(self):
        values = payslip.build_values(
            {
                **payslip.DEFAULTS,
                "month": 12,
                "year": 2025,
                "salary_shown": "42000",
                "absent_deduction": "4062",
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "dec.pdf")
            payslip.generate_pdf(values, path)
            page = fitz.open(path)[0]
        edges = {
            word[4]: word[2]
            for word in page.get_text("words")
            if word[4] in {"200.00", "4062.00", "4262.00", "37738.00"}
        }
        self.assertEqual(set(edges), {"200.00", "4062.00", "4262.00", "37738.00"})
        self.assertLess(max(edges.values()) - min(edges.values()), 0.5)


if __name__ == "__main__":
    unittest.main()
