import calendar
import os
import re

from flask import Flask, render_template, request, send_from_directory

import payslip

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
MONTHS = list(calendar.month_name)[1:]

app = Flask(__name__)
os.makedirs(OUTPUT_DIR, exist_ok=True)


@app.route("/", methods=["GET"])
def index():
    return render_template(
        "index.html",
        defaults=payslip.DEFAULTS,
        form=payslip.DEFAULTS,
        months=MONTHS,
        error=None,
        result=None,
    )


@app.route("/generate", methods=["POST"])
def generate():
    form = request.form.to_dict()
    try:
        values = payslip.build_values(form)
    except (ValueError, KeyError, TypeError) as exc:
        return render_template(
            "index.html",
            defaults=payslip.DEFAULTS,
            form=form,
            months=MONTHS,
            error=str(exc),
            result=None,
        ), 400

    month = calendar.month_name[int(form["month"])]
    name = re.sub(r"[^A-Za-z0-9]+", "_", form["employee_name"]).strip("_") or "Employee"
    stem = f"Payslip_{month}_{form['year']}_{name}"
    pdf_name = f"{stem}.pdf"
    preview_name = f"{stem}.png"

    payslip.generate_pdf(values, os.path.join(OUTPUT_DIR, pdf_name))
    payslip.render_preview(
        os.path.join(OUTPUT_DIR, pdf_name),
        os.path.join(OUTPUT_DIR, preview_name),
    )

    return render_template(
        "index.html",
        defaults=payslip.DEFAULTS,
        form=form,
        months=MONTHS,
        error=None,
        result={"pdf": pdf_name, "preview": preview_name},
    )


@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


@app.route("/preview/<filename>")
def preview(filename):
    return send_from_directory(OUTPUT_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
