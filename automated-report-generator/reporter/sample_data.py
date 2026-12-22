"""Create SAMPLE (made-up) messy sales files to demo the tool: python -m reporter.sample_data

The problems are deliberate: duplicate orders, mixed date formats, blank amounts, stray spaces,
inconsistent capitals, a negative quantity and one file with the wrong columns.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

REGIONS = ["Chennai", "Coimbatore", "Madurai", "Trichy", "Salem"]
PRODUCTS = {"Laptop": 52000, "Monitor": 11000, "Keyboard": 1500, "Mouse": 700, "Headset": 2400, "Webcam": 3200}


def make(folder: Path = Path("data/input"), seed: int = 7) -> list[Path]:
    rnd = random.Random(seed)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    order_id = 1000
    for week in range(4):
        rows = []
        for _ in range(60):
            order_id += 1
            d = date(2026, 12, 1) + timedelta(days=week * 7 + rnd.randint(0, 6))
            product = rnd.choice(list(PRODUCTS))
            qty = rnd.randint(1, 4)
            amount = PRODUCTS[product] * qty * rnd.uniform(0.9, 1.05)
            date_text = rnd.choice([d.isoformat(), d.strftime("%d/%m/%Y"), d.strftime("%d-%b-%Y")])
            region = rnd.choice(REGIONS)
            region = rnd.choice([region, f" {region} ", region.upper(), region.lower()])
            rows.append({"Order ID": order_id, "Order Date": date_text, "Region": region,
                         "Product": product, "Quantity": qty, "Amount": f"{amount:,.2f}"})
        rows.append(dict(rows[0]))                                   # duplicate order
        rows.append({**rows[1], "Order ID": order_id + 900, "Amount": ""})  # blank amount
        rows.append({**rows[2], "Order ID": order_id + 901, "Order Date": "31/02/2026"})  # impossible date
        rows.append({**rows[3], "Order ID": order_id + 902, "Quantity": -2})  # negative quantity
        path = folder / f"sales_week{week + 1}.csv"
        pd.DataFrame(rows).to_csv(path, index=False)
        paths.append(path)
    bad = folder / "notes_wrong_columns.csv"
    pd.DataFrame({"note": ["this file has the wrong columns and is skipped"]}).to_csv(bad, index=False)
    paths.append(bad)
    return paths


if __name__ == "__main__":
    for p in make():
        print("wrote", p)
