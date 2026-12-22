import calendar
import csv
import io
import os
import re
import zipfile

from flask import Flask, render_template, request, send_file, send_from_directory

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


@app.route("/bulk", methods=["POST"])
def bulk_generate():
    upload = request.files.get("csv_file")
    month = request.form.get("month", payslip.DEFAULTS["month"])
    year = request.form.get("year", payslip.DEFAULTS["year"])
    if not upload or not upload.filename:
        return render_template("index.html", defaults=payslip.DEFAULTS, form=payslip.DEFAULTS, months=MONTHS, error="Choose a CSV file for bulk generation.", result=None), 400

    rows = list(csv.DictReader(io.StringIO(upload.stream.read().decode("utf-8-sig"))))
    if not rows:
        return render_template("index.html", defaults=payslip.DEFAULTS, form=payslip.DEFAULTS, months=MONTHS, error="CSV file has no rows.", result=None), 400

    archive = io.BytesIO()
    created = 0
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for index, row in enumerate(rows, start=1):
            data = {**payslip.DEFAULTS, **{k: v for k, v in row.items() if v not in (None, "")}}
            data["month"] = row.get("month") or month
            data["year"] = row.get("year") or year
            try:
                values = payslip.build_values(data)
            except (ValueError, KeyError, TypeError) as exc:
                return render_template("index.html", defaults=payslip.DEFAULTS, form=payslip.DEFAULTS, months=MONTHS, error=f"Row {index}: {exc}", result=None), 400

            name = re.sub(r"[^A-Za-z0-9]+", "_", str(data.get("employee_name", "Employee"))).strip("_") or "Employee"
            month_name = calendar.month_name[int(data["month"])]
            pdf_name = f"Payslip_{month_name}_{data['year']}_{name}.pdf"
            pdf_path = os.path.join(OUTPUT_DIR, pdf_name)
            payslip.generate_pdf(values, pdf_path)
            bundle.write(pdf_path, arcname=pdf_name)
            created += 1

    archive.seek(0)
    return send_file(archive, mimetype="application/zip", as_attachment=True, download_name=f"payslips_{created}.zip")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
