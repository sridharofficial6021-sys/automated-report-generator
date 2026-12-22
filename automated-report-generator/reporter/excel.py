"""Write the styled Excel report."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .clean import QualityLog
from .config import Config
from .summarize import Summary

FONT = "Arial"
HEAD = PatternFill("solid", start_color="1F4E79")
MONEY = '#,##0.00'


def _header(ws, row: int, labels: list[str]) -> None:
    for i, label in enumerate(labels, start=1):
        c = ws.cell(row, i, label)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(horizontal="center")


def _table(ws, start_row: int, df: pd.DataFrame, money_cols: set[str], pct_cols: set[str]) -> int:
    _header(ws, start_row, [c.replace("_", " ").title() for c in df.columns])
    for r, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        for c, value in enumerate(row, start=1):
            cell = ws.cell(r, c, value)
            cell.font = Font(name=FONT, size=10)
            col = df.columns[c - 1]
            if col in money_cols:
                cell.number_format = MONEY
            elif col in pct_cols:
                cell.number_format = "0.0%"
    last = start_row + len(df)
    # Totals row with live formulas, so edits in Excel stay consistent.
    ws.cell(last + 1, 1, "Total").font = Font(name=FONT, bold=True)
    for c, col in enumerate(df.columns, start=1):
        if col in money_cols or col in {"orders", "units"}:
            letter = get_column_letter(c)
            cell = ws.cell(last + 1, c, f"=SUM({letter}{start_row + 1}:{letter}{last})")
            cell.font = Font(name=FONT, bold=True)
            cell.number_format = MONEY if col in money_cols else "0"
    return last


def _autowidth(ws) -> None:
    for col in ws.columns:
        width = max((len(str(c.value)) for c in col if c.value is not None), default=8)
        ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 45)


def write_excel(path: Path, df: pd.DataFrame, summary: Summary, qlog: QualityLog,
                cfg: Config, period_label: str) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws["A1"] = cfg.report_title
    ws["A1"].font = Font(name=FONT, bold=True, size=16)
    ws["A2"] = f"Period: {period_label}"
    ws["A2"].font = Font(name=FONT, italic=True, color="595959")
    _header(ws, 4, ["KPI", "Value"])
    for i, (name, value) in enumerate(summary.kpis.items(), start=5):
        ws.cell(i, 1, name).font = Font(name=FONT)
        cell = ws.cell(i, 2, value)
        cell.font = Font(name=FONT, bold=True)
        cell.number_format = MONEY if name in {"Revenue", "Average order value"} else "#,##0"
    ws["D4"] = f"Amounts in {cfg.currency}"
    ws["D4"].font = Font(name=FONT, italic=True, size=9)

    reg = wb.create_sheet("By Region")
    last = _table(reg, 1, summary.by_region, {"revenue"}, {"share"})
    chart = BarChart()
    chart.title = "Revenue by region"
    chart.add_data(Reference(reg, min_col=4, min_row=1, max_row=last), titles_from_data=True)
    chart.set_categories(Reference(reg, min_col=1, min_row=2, max_row=last))
    chart.legend = None
    chart.roundedCorners = False
    chart.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    reg.add_chart(chart, "H2")

    prod = wb.create_sheet("By Product")
    _table(prod, 1, summary.by_product, {"revenue"}, {"share"})

    day = wb.create_sheet("Daily Trend")
    _header(day, 1, ["Date", "Revenue"])
    for r, row in enumerate(summary.by_day.itertuples(index=False), start=2):
        day.cell(r, 1, row.date).number_format = "DD MMM YYYY"
        day.cell(r, 2, row.revenue).number_format = MONEY
    if len(summary.by_day) > 1:
        line = LineChart()
        line.title = "Daily revenue"
        line.add_data(Reference(day, min_col=2, min_row=1, max_row=len(summary.by_day) + 1),
                      titles_from_data=True)
        line.set_categories(Reference(day, min_col=1, min_row=2, max_row=len(summary.by_day) + 1))
        line.legend = None
        line.roundedCorners = False
        line.title.overlay = False
        line.x_axis.delete = False
        line.y_axis.delete = False
        line.x_axis.number_format = "DD MMM"
        day.add_chart(line, "D2")

    detail = wb.create_sheet("Detail")
    out = df.copy()
    out[cfg.date_column] = out[cfg.date_column].dt.date
    _header(detail, 1, [c.replace("_", " ").title() for c in out.columns])
    for r, row in enumerate(out.itertuples(index=False), start=2):
        for c, value in enumerate(row, start=1):
            detail.cell(r, c, value)
    detail.freeze_panes = "A2"
    detail.auto_filter.ref = detail.dimensions

    dq = wb.create_sheet("Data Quality")
    _header(dq, 1, ["Check", "Count"])
    for r, (name, value) in enumerate(qlog.as_rows(), start=2):
        dq.cell(r, 1, name)
        dq.cell(r, 2, value)
    dq.cell(len(qlog.as_rows()) + 3, 1, "Files skipped: " + (", ".join(qlog.files_skipped) or "none"))

    for sheet in wb.worksheets:
        _autowidth(sheet)
    wb.save(path)
    return path
