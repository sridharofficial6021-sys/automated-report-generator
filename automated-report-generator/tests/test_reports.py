from openpyxl import load_workbook

from reporter.cli import EXIT_EMPTY, EXIT_INPUT, EXIT_OK, main


def test_end_to_end_creates_excel_and_pdf(sample_dir, tmp_path):
    out = tmp_path / "out"
    code = main(["--config", str(tmp_path / "none.yaml"), "--input", str(sample_dir),
                 "--output", str(out), "--month", "2026-12"])
    assert code == EXIT_OK
    xlsx, pdf = out / "report_2026-12.xlsx", out / "report_2026-12.pdf"
    assert xlsx.exists() and pdf.exists() and pdf.stat().st_size > 5000
    wb = load_workbook(xlsx)
    assert wb.sheetnames == ["Summary", "By Region", "By Product", "Daily Trend", "Detail", "Data Quality"]
    dq = {r[0]: r[1] for r in wb["Data Quality"].iter_rows(min_row=2, max_row=10, values_only=True)}
    assert dq["Duplicate rows removed"] == 4
    assert dq["Clean rows in report"] == 240
    assert (out / "reporter.log").read_text(encoding="utf-8").count("Read sales_week") == 4


def test_missing_input_returns_exit_code(tmp_path):
    assert main(["--input", str(tmp_path / "x"), "--output", str(tmp_path / "o")]) == EXIT_INPUT


def test_month_with_no_rows(sample_dir, tmp_path):
    assert main(["--input", str(sample_dir), "--output", str(tmp_path / "o"), "--month", "2025-01"]) == EXIT_EMPTY


def test_no_pdf_flag(sample_dir, tmp_path):
    out = tmp_path / "o"
    assert main(["--input", str(sample_dir), "--output", str(out), "--no-pdf"]) == EXIT_OK
    assert not list(out.glob("*.pdf"))
