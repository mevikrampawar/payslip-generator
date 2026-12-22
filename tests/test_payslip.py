import os
import tempfile
import unittest

import fitz

import payslip


class PayslipTests(unittest.TestCase):
    def test_default_output_matches_template_pixels(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "default.pdf")
            template_values = {
                **payslip.DEFAULTS,
                "month": 1,
                "year": 2026,
                "salary_shown": "42000",
                "holidays": "0",
                "present_days": "31",
                "half_day": "0",
                "absent_days": "2",
                "late_mark": "2",
                "leave_days": "0",
                "extra": "0",
                "leave_available": "0",
                "leave_taken": "0",
                "balance_leave": "0",
                "absent_deduction": "0",
            }
            payslip.generate_pdf(payslip.build_values(template_values), path)
            original = fitz.open(payslip.TEMPLATE)[0].get_pixmap(
                matrix=fitz.Matrix(1, 1), colorspace=fitz.csGRAY
            )
            generated = fitz.open(path)[0].get_pixmap(
                matrix=fitz.Matrix(1, 1), colorspace=fitz.csGRAY
            )
            self.assertEqual(original.samples, generated.samples)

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


if __name__ == "__main__":
    unittest.main()
