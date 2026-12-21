# Payslip Generator

## Goal
Local web app that produces a salary slip PDF visually identical to the January 2026 template, with only variable values replaced.

## Decisions (confirmed)
- Template: `assets/template.pdf` (copy of January slip), never overwritten.
- Stack: Python + Flask + PyMuPDF in project-local `.venv`.
- Inputs: month + year, salary to show, actual salary, and all variable slip fields pre-filled from January.
- `Salary Days` auto-computed from month/year; other day/leave fields manual.
- Earnings split: 90% SALARY, 8.33095% BONUS, remainder TRAVEL, rounded to whole rupees with TRAVEL absorbing residual.
- Deductions: Professional Tax fixed at 200; Net Pay = shown − 200 − absent deduction; block salary < 200.
- Output: preview image + browser download, plus copy in `output/Payslip_<Month>_<Year>_<Name>.pdf`.
- UI: single page, inputs left, preview right.

## Files
- `app.py` — Flask routes for form, generate, download.
- `payslip.py` — PDF field replacement using PyMuPDF redactions at exact character positions.
- `templates/index.html`, `static/style.css` — form and preview UI.
- `requirements.txt` — Flask, PyMuPDF.
- `assets/template.pdf` — locked master template.

## Criteria
- Generated PDF preserves logo, stamp, grid, fonts, sizes, and page dimensions.
- Only intended values change; totals are internally consistent.
- Form validation rejects actual > shown and invalid month/year.
- App runs with `./run.sh` and serves on localhost.
