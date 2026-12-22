"""Read every CSV/Excel file in a folder and clean the data, logging each fix."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .config import Config

log = logging.getLogger(__name__)
SUPPORTED = {".csv", ".xlsx"}


class InputError(Exception):
    """Raised when the input folder or files cannot be used."""


@dataclass
class QualityLog:
    """Counts of every fix, shown in the report's Data Quality sheet."""

    files_read: list[str] = field(default_factory=list)
    files_skipped: list[str] = field(default_factory=list)
    rows_in: int = 0
    duplicates_removed: int = 0
    bad_dates_removed: int = 0
    missing_amount_removed: int = 0
    negative_rows_removed: int = 0
    text_values_standardised: int = 0
    rows_out: int = 0

    def as_rows(self) -> list[tuple[str, object]]:
        return [
            ("Files read", len(self.files_read)),
            ("Files skipped (wrong columns or unreadable)", len(self.files_skipped)),
            ("Rows read", self.rows_in),
            ("Duplicate rows removed", self.duplicates_removed),
            ("Rows with unreadable dates removed", self.bad_dates_removed),
            ("Rows with missing amount removed", self.missing_amount_removed),
            ("Rows with negative quantity/amount removed", self.negative_rows_removed),
            ("Text values standardised (spaces/case)", self.text_values_standardised),
            ("Clean rows in report", self.rows_out),
        ]


def read_folder(folder: Path, cfg: Config, qlog: QualityLog) -> pd.DataFrame:
    folder = Path(folder)
    if not folder.is_dir():
        raise InputError(f"Input folder not found: {folder}")
    frames = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in SUPPORTED:
            continue
        try:
            df = pd.read_csv(path, dtype=str) if path.suffix.lower() == ".csv" else pd.read_excel(path, dtype=str)
        except Exception as exc:  # one broken file must not stop the whole report
            log.warning("Skipping %s: %s", path.name, exc)
            qlog.files_skipped.append(path.name)
            continue
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
        missing = set(cfg.required_columns) - set(df.columns)
        if missing:
            log.warning("Skipping %s: missing columns %s", path.name, sorted(missing))
            qlog.files_skipped.append(path.name)
            continue
        df["source_file"] = path.name
        frames.append(df[[*cfg.required_columns, "source_file"]])
        qlog.files_read.append(path.name)
        log.info("Read %s (%d rows)", path.name, len(df))
    if not frames:
        raise InputError(f"No usable .csv/.xlsx files in {folder}")
    data = pd.concat(frames, ignore_index=True)
    qlog.rows_in = len(data)
    return data


def _parse_dates(series: pd.Series) -> pd.Series:
    """Accept 2026-12-01, 01/12/2026 (day first) and 1-Dec-2026."""
    parsed = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y", "%d %b %Y"):
        missing = parsed.isna()
        if not missing.any():
            break
        parsed[missing] = pd.to_datetime(series[missing], format=fmt, errors="coerce")
    return parsed


def clean(data: pd.DataFrame, cfg: Config, qlog: QualityLog) -> pd.DataFrame:
    df = data.copy()
    for col in ("region", "product"):
        before = df[col].copy()
        df[col] = df[col].fillna("Unknown").str.strip().str.title()
        qlog.text_values_standardised += int((before.fillna("Unknown") != df[col]).sum())

    df[cfg.date_column] = _parse_dates(df[cfg.date_column].astype(str).str.strip())
    bad_dates = df[cfg.date_column].isna()
    qlog.bad_dates_removed = int(bad_dates.sum())
    df = df[~bad_dates]

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1).astype(int)
    df[cfg.amount_column] = pd.to_numeric(
        df[cfg.amount_column].astype(str).str.replace(",", "").str.replace("₹", "").str.strip(),
        errors="coerce",
    )
    missing_amount = df[cfg.amount_column].isna()
    qlog.missing_amount_removed = int(missing_amount.sum())
    df = df[~missing_amount]

    negative = (df["quantity"] <= 0) | (df[cfg.amount_column] < 0)
    qlog.negative_rows_removed = int(negative.sum())
    df = df[~negative]

    before = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    qlog.duplicates_removed = before - len(df)

    df = df.sort_values(cfg.date_column).reset_index(drop=True)
    qlog.rows_out = len(df)
    for name, value in qlog.as_rows():
        log.info("%s: %s", name, value)
    return df


def filter_month(df: pd.DataFrame, cfg: Config, month: str | None) -> pd.DataFrame:
    """Keep one month ('2026-12'); None keeps everything."""
    if not month:
        return df
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise InputError(f"--month must look like 2026-12, got '{month}'")
    period = pd.Period(month, freq="M")
    return df[df[cfg.date_column].dt.to_period("M") == period]
