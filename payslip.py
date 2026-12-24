from decimal import Decimal, ROUND_HALF_UP
import calendar
import os
import shutil
import tempfile
from dataclasses import dataclass
from typing import Optional

import fitz

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "template.pdf")

FONT_XREFS = {"F1": 12, "F2": 20, "F3": 28, "F4": 36, "F5": 44}
FALLBACKS = {"F1": "tiro", "F2": "cour", "F3": "cour", "F4": "hebo", "F5": "helv"}


@dataclass
class Field:
    key: str
    match: str
    font: str
    align: str
    y: Optional[float] = None
    x: Optional[float] = None
    right: Optional[float] = None


FIELDS = [
    Field("month_line", "Payslip For January'2026", "F2", "left"),
    Field("code", ": 856", "F2", "left"),
    Field("name", ": Nikhil Dhotre", "F2", "left"),
    Field("designation", "Desig. : Architect", "F2", "left"),
    Field("office", "Office : Mumbai", "F2", "left"),
    Field("joining", "08-Sep-25", "F2", "left"),
    Field("salary_days", "31", "F2", "right", y=168.12, x=462.24),
    Field("holidays", "0", "F2", "right", y=168.12, x=647.28),
    Field("present_days", "31", "F2", "right", y=178.2, x=462.24),
    Field("half_day", "0", "F2", "right", y=178.2, x=649.68),
    Field("absent_days", "2", "F2", "right", y=189.0, x=466.8),
    Field("late_mark", "2", "F2", "right", y=189.0, x=649.68),
    Field("leave_days", "0", "F2", "right", y=199.8, x=466.8),
    Field("extra", "0", "F2", "right", y=210.6, x=466.8),
    Field("salary_per_month", "42000.00", "F2", "right", y=221.4, x=435.6),
    Field("salary_earning", "37,800", "F2", "right", y=264.72, x=221.04),
    Field("professional_tax", "200.00", "F2", "right", y=264.6, x=439.56),
    Field("leave_available", "0", "F2", "right", y=264.6, x=618.0),
    Field("leave_taken", "0", "F2", "right", y=264.6, x=691.8),
    Field("bonus", "3,499", "F2", "right", y=275.28, x=225.36),
    Field("absent_deduction", "00.00", "F2", "right", y=275.28, x=430.56, right=466.4),
    Field("travel", "701", "F2", "right", y=285.96, x=234.6),
    Field("gross_pay", "42,000.00", "F2", "right", y=330.0, x=207.24),
    Field("deductions_total", "200.00", "F2", "right", y=329.88, x=439.8),
    Field("balance_leave", "0", "F2", "right", y=330.0, x=617.88),
    Field("net_pay", "41800.00", "F2", "right", y=362.28, x=431.04),
    Field("ctc", "42,000.00", "F4", "right", y=448.32, x=217.08),
]


def dec(value):
    return Decimal(str(value))


def round_zero(value):
    return dec(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def money(value, comma=False):
    q = dec(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{q:,.2f}" if comma else f"{q:.2f}"


def whole(value):
    return f"{int(round_zero(value)):,}"


def build_values(form):
    month = int(form["month"])
    year = int(form["year"])
    shown = dec(form["salary_shown"])
    professional_tax = Decimal("200")
    if shown < professional_tax:
        raise ValueError("Salary to be shown must be at least 200.")

    salary_earning = round_zero(shown * Decimal("0.9"))
    bonus = round_zero(shown * Decimal(3499) / Decimal(42000))
    travel = round_zero(shown) - salary_earning - bonus
    absent_deduction = dec(form.get("absent_deduction", 0))
    if absent_deduction < 0:
        raise ValueError("Absent deduction cannot be negative.")
    deductions_total = professional_tax + absent_deduction
    net_pay = shown - deductions_total
    gross_pay = shown

    days_in_month = calendar.monthrange(year, month)[1]
    daily_rate = shown / Decimal(days_in_month)
    absent_days = int(round_zero(absent_deduction / daily_rate)) if absent_deduction > 0 else 0
    present_days = days_in_month - absent_days
    return {
        "month_line": f"Payslip For {calendar.month_name[month]}'{year}",
        "code": f": {form['code']}",
        "name": f": {form['employee_name']}",
        "designation": f"Desig. : {form['designation']}",
        "office": f"Office : {form['office']}",
        "joining": str(form["joining"]),
        "salary_days": str(days_in_month),
        "holidays": str(int(form.get("holidays", 0) or 0)),
        "present_days": str(present_days),
        "half_day": str(int(form.get("half_day", 0) or 0)),
        "absent_days": str(absent_days),
        "late_mark": str(int(form.get("late_mark", 0) or 0)),
        "leave_days": str(int(form.get("leave_days", 0) or 0)),
        "extra": str(int(form.get("extra", 0) or 0)),
        "salary_per_month": money(shown),
        "salary_earning": whole(salary_earning),
        "professional_tax": money(professional_tax),
        "leave_available": str(int(form.get("leave_available", 0) or 0)),
        "leave_taken": str(int(form.get("leave_taken", 0) or 0)),
        "bonus": whole(bonus),
        "absent_deduction": money(absent_deduction).zfill(5),
        "travel": whole(travel),
        "gross_pay": money(shown, comma=True),
        "deductions_total": money(deductions_total),
        "balance_leave": str(int(form.get("balance_leave", 0) or 0)),
        "net_pay": money(net_pay),
        "ctc": money(shown, comma=True),
    }


DEFAULTS = {
    "month": 1,
    "year": 2026,
    "salary_shown": "42000",
    "code": "856",
    "employee_name": "Nikhil Dhotre",
    "designation": "Architect",
    "office": "Mumbai",
    "joining": "08-Sep-25",
    "holidays": "0",
    "present_days": "31",
    "half_day": "0",
    "absent_days": "0",
    "late_mark": "0",
    "leave_days": "0",
    "extra": "0",
    "leave_available": "0",
    "leave_taken": "0",
    "absent_deduction": "0",
    "balance_leave": "0",
}


def all_chars(page):
    raw = page.get_text("rawdict")
    return [
        char
        for block in raw["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
        for char in span["chars"]
    ]


def locate(chars, field):
    text = "".join(char["c"] for char in chars)
    cursor = 0
    while cursor < len(text):
        index = text.find(field.match, cursor)
        if index < 0:
            raise ValueError(f"Template field not found: {field.key}")
        selected = chars[index : index + len(field.match)]
        origin = selected[0]["origin"]
        if field.y is not None and abs(origin[1] - field.y) > 1.0:
            cursor = index + 1
            continue
        if field.x is not None and abs(origin[0] - field.x) > 1.0:
            cursor = index + 1
            continue
        return selected
    raise ValueError(f"Template field not found: {field.key}")


def redaction_rect(selected):
    rect = fitz.Rect(selected[0]["bbox"])
    for char in selected[1:]:
        rect |= fitz.Rect(char["bbox"])
    return fitz.Rect(rect.x0 - 0.2, rect.y0 - 0.25, rect.x1 - 0.3, rect.y1 + 0.25)


def draw_text(page, baseline, right_edge, text, field, font_objects):
    size = 7.6
    font_key = field.font
    subset = font_objects[font_key]
    fallback = FALLBACKS[font_key]
    pieces = []
    total = 0.0
    for char in text:
        if char != " " and subset.has_glyph(ord(char)):
            name = f"TMPL_{font_key}"
            width = subset.text_length(char, size)
        else:
            name = fallback
            width = fitz.get_text_length(char, fontname=name, fontsize=size)
        pieces.append((char, name, width))
        total += width

    x = baseline[0] if field.align == "left" else right_edge - total
    y = baseline[1]
    for char, name, width in pieces:
        page.insert_text(
            (x, y),
            char,
            fontname=name,
            fontsize=size,
            color=(0, 0, 0),
            overlay=True,
        )
        x += width


def generate_pdf(values, output_path):
    doc = fitz.open(TEMPLATE)
    page = doc[0]
    chars = all_chars(page)

    font_dir = tempfile.mkdtemp(prefix="payslip_fonts_")
    try:
        font_paths = {}
        font_objects = {}
        for key, xref in FONT_XREFS.items():
            info = doc.extract_font(xref)
            path = os.path.join(font_dir, f"{key}.{info[1] or 'ttf'}")
            with open(path, "wb") as handle:
                handle.write(info[-1])
            font_paths[key] = path
            font_objects[key] = fitz.Font(fontfile=path)

        plan = []
        for field in FIELDS:
            value = values[field.key]
            if value == field.match:
                continue
            selected = locate(chars, field)
            plan.append((field, selected, value))

        for _field, selected, _value in plan:
            page.add_redact_annot(redaction_rect(selected), fill=(1, 1, 1))
        page.apply_redactions(
            images=fitz.PDF_REDACT_IMAGE_NONE,
            graphics=fitz.PDF_REDACT_LINE_ART_NONE,
            text=fitz.PDF_REDACT_TEXT_REMOVE,
        )

        used_fonts = {field.font for field in FIELDS}
        for key in used_fonts:
            page.insert_font(fontname=f"TMPL_{key}", fontfile=font_paths[key])

        for field, selected, value in plan:
            baseline = selected[0]["origin"]
            right_edge = field.right if field.right is not None else max(char["bbox"][2] for char in selected)
            draw_text(page, baseline, right_edge, value, field, font_objects)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        doc.save(output_path, garbage=4, deflate=True)
    finally:
        shutil.rmtree(font_dir, ignore_errors=True)
        doc.close()


def render_preview(pdf_path, png_path):
    doc = fitz.open(pdf_path)
    try:
        pixmap = doc[0].get_pixmap(matrix=fitz.Matrix(1.6, 1.6))
        pixmap.save(png_path)
    finally:
        doc.close()
