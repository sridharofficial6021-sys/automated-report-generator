# Automated Report Generator

![tests](https://github.com/sridharofficial6021-sys/automated-report-generator/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

A Python automation tool that reads every messy CSV/Excel sales file in a folder, cleans the data, and
produces a formatted **Excel report** (KPIs, region/product tables with live totals, charts, a data-quality
log) and a **one-page PDF summary** — with logging, clear exit codes, and a schedule-friendly CLI.

## The problem it solves

Small businesses export sales from several systems every week. The files have duplicate orders, three
different date formats, blank amounts, stray spaces and inconsistent capitals. Someone spends hours every
month cleaning them in Excel. This tool does it in about a second and records every fix it made.

## Features

- Reads all `.csv` and `.xlsx` files in a folder; skips (and logs) files with the wrong columns
- Cleans: mixed date formats (`2026-12-05`, `05/12/2026`, `05-Dec-2026`), impossible dates, `₹1,500.50`
  style amounts, blank amounts, negative quantities, duplicate order IDs, spacing/capitalisation
- Excel report with six sheets: Summary KPIs, By Region (+ bar chart), By Product, Daily Trend
  (+ line chart), Detail (filterable), Data Quality (count of every fix)
- PDF one-pager with KPIs, a chart and top products
- `--month 2026-12` filter, `config.yaml` settings, log file, exit codes (0 ok, 2 bad input, 3 no data)
- Runs unattended from cron

## Tech stack

Python 3.10+ · pandas · openpyxl · fpdf2 · matplotlib · PyYAML · argparse · logging · pytest · GitHub Actions

## How it works

```mermaid
flowchart LR
    A[data/input/*.csv, *.xlsx] --> B[clean.py<br/>read + clean + QualityLog]
    B --> C[summarize.py<br/>KPIs, groups, daily trend]
    C --> D[excel.py<br/>6-sheet workbook]
    C --> E[pdf.py<br/>one-page summary]
    F[config.yaml + CLI flags] --> B
```

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m reporter.sample_data          # makes SAMPLE messy files in data/input/
python -m reporter --month 2026-12      # writes output/report_2026-12.xlsx and .pdf
pytest --cov
```

Example log:

```
INFO    Files read: 4
INFO    Files skipped (wrong columns or unreadable): 1
INFO    Rows read: 256
INFO    Duplicate rows removed: 4
INFO    Rows with unreadable dates removed: 4
INFO    Rows with missing amount removed: 4
INFO    Rows with negative quantity/amount removed: 4
INFO    Text values standardised (spaces/case): 185
INFO    Clean rows in report: 240
INFO    Excel report: output/report_2026-12.xlsx
INFO    PDF summary:  output/report_2026-12.pdf
```

The sample data is generated (made up) so the project runs anywhere. To use real data, put your own files
with the columns `order_id, order_date, region, product, quantity, amount` in `data/input/`, or change
`required_columns` in `config.yaml`.

## Run it every month automatically (cron)

```bash
crontab -e
# 07:00 on the 1st of every month:
0 7 1 * * cd /home/<you>/automated-report-generator && .venv/bin/python -m reporter --month $(date -d "last month" +\%Y-\%m)
```

## Tests

13 tests (about 97% coverage): date parsing, each cleaning rule and its count, folder reading and skipping,
config validation, month filter, and end-to-end report creation including sheet names and exit codes.

## What I learned

Defensive data cleaning (never let one bad file stop the run), logging instead of print, exit codes for
automation, and writing reports with formulas so totals stay correct when edited.

## Licence

MIT
