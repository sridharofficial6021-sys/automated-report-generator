"""Turn clean rows into KPIs and grouped tables."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import Config


@dataclass
class Summary:
    kpis: dict[str, float]
    by_region: pd.DataFrame
    by_product: pd.DataFrame
    by_day: pd.DataFrame


def summarize(df: pd.DataFrame, cfg: Config) -> Summary:
    amt = cfg.amount_column
    revenue = float(df[amt].sum())
    orders = int(len(df))
    kpis = {
        "Revenue": revenue,
        "Orders": orders,
        "Units sold": int(df["quantity"].sum()),
        "Average order value": revenue / orders if orders else 0.0,
    }

    def group(col: str) -> pd.DataFrame:
        g = (df.groupby(col)
               .agg(orders=("order_id", "count"), units=("quantity", "sum"), revenue=(amt, "sum"))
               .sort_values("revenue", ascending=False)
               .reset_index())
        g["share"] = g["revenue"] / revenue if revenue else 0.0
        return g

    by_day = (df.groupby(df[cfg.date_column].dt.date)[amt].sum()
                .rename("revenue").reset_index()
                .rename(columns={cfg.date_column: "date"}))
    return Summary(kpis=kpis, by_region=group("region"), by_product=group("product"), by_day=by_day)
