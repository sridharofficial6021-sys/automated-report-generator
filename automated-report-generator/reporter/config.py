"""Load settings from a YAML file, with safe defaults."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Config:
    input_dir: Path = Path("data/input")
    output_dir: Path = Path("output")
    date_column: str = "order_date"
    amount_column: str = "amount"
    required_columns: list[str] = field(
        default_factory=lambda: ["order_id", "order_date", "region", "product", "quantity", "amount"]
    )
    report_title: str = "Monthly Sales Report"
    currency: str = "INR"


def load_config(path: Path | None) -> Config:
    """Read YAML; any key not given keeps its default. A missing file means all defaults."""
    if path is None or not Path(path).exists():
        return Config()
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    cfg = Config()
    for key, value in raw.items():
        if not hasattr(cfg, key):
            raise ValueError(f"Unknown setting '{key}' in {path}")
        setattr(cfg, key, Path(value) if key.endswith("_dir") else value)
    return cfg
