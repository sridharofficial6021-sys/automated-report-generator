"""Command line: python -m reporter --input data/input --output output --month 2026-12"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import __version__
from .clean import InputError, QualityLog, clean, filter_month, read_folder
from .config import load_config
from .excel import write_excel
from .pdf import write_pdf
from .summarize import summarize

EXIT_OK, EXIT_INPUT, EXIT_EMPTY = 0, 2, 3


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="reporter", description="Clean sales files and build Excel + PDF reports.")
    p.add_argument("--config", type=Path, default=Path("config.yaml"), help="YAML settings file")
    p.add_argument("--input", type=Path, help="Folder with .csv/.xlsx files (overrides config)")
    p.add_argument("--output", type=Path, help="Folder for the reports (overrides config)")
    p.add_argument("--month", help="Only this month, e.g. 2026-12")
    p.add_argument("--no-pdf", action="store_true", help="Skip the PDF")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=f"reporter {__version__}")
    return p


def setup_logging(output_dir: Path, verbose: bool) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        handlers=[logging.StreamHandler(sys.stdout),
                  logging.FileHandler(output_dir / "reporter.log", encoding="utf-8")],
        force=True,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_config(args.config)
    if args.input:
        cfg.input_dir = args.input
    if args.output:
        cfg.output_dir = args.output
    setup_logging(cfg.output_dir, args.verbose)
    log = logging.getLogger("reporter")

    qlog = QualityLog()
    try:
        data = clean(read_folder(cfg.input_dir, cfg, qlog), cfg, qlog)
        data = filter_month(data, cfg, args.month)
    except InputError as exc:
        log.error("%s", exc)
        return EXIT_INPUT
    if data.empty:
        log.error("No rows left for %s. Nothing to report.", args.month or "the data")
        return EXIT_EMPTY

    label = args.month or (f"{data[cfg.date_column].min():%d %b %Y} – {data[cfg.date_column].max():%d %b %Y}")
    summary = summarize(data, cfg)
    stem = f"report_{args.month or 'all'}"
    xlsx = write_excel(cfg.output_dir / f"{stem}.xlsx", data, summary, qlog, cfg, label)
    log.info("Excel report: %s", xlsx)
    if not args.no_pdf:
        pdf = write_pdf(cfg.output_dir / f"{stem}.pdf", summary, cfg, label.replace("–", "-"))
        log.info("PDF summary:  %s", pdf)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
