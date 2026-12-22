"""One-page PDF summary with a chart."""

from __future__ import annotations

import tempfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no screen needed (works on servers and in cron)
import matplotlib.pyplot as plt  # noqa: E402
from fpdf import FPDF  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from .config import Config  # noqa: E402
from .summarize import Summary  # noqa: E402


def write_pdf(path: Path, summary: Summary, cfg: Config, period_label: str) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        chart = Path(tmp) / "region.png"
        fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
        data = summary.by_region
        ax.barh(data["region"][::-1], data["revenue"][::-1], color="#1F4E79")
        ax.set_xlabel(f"Revenue ({cfg.currency})")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1e5:,.1f} L" if v >= 1e5 else f"{v:,.0f}"))
        ax.set_title("Revenue by region")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        fig.savefig(chart)
        plt.close(fig)

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 18)
        pdf.cell(0, 10, cfg.report_title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 6, f"Period: {period_label}", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        pdf.set_font("Helvetica", "", 11)
        for name, value in summary.kpis.items():
            text = f"{value:,.2f} {cfg.currency}" if name in {"Revenue", "Average order value"} else f"{value:,}"
            pdf.cell(70, 8, name)
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 11)
        pdf.ln(3)
        pdf.image(str(chart), w=180)
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(0, 8, "Top products", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for row in summary.by_product.head(5).itertuples(index=False):
            pdf.cell(90, 7, str(row.product))
            pdf.cell(0, 7, f"{row.revenue:,.2f} {cfg.currency} ({row.share:.0%})", new_x="LMARGIN", new_y="NEXT")
        pdf.output(str(path))
    return path
