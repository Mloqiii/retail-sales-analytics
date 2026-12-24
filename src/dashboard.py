"""Build the live dashboard: one HTML page with the pipeline's results inside it."""
import json
from pathlib import Path

import pandas as pd

from src.generate_data import PRODUCTS

SEGMENTS = ["Champions", "At risk", "Regular", "Lapsed"]


def payload(df: pd.DataFrame, report: dict, monthly: pd.DataFrame,
            top: pd.DataFrame, customers: pd.DataFrame) -> dict:
    names = top["product"].tolist()
    # Each order becomes one number, with one bit per product, so the page can count any basket
    bit = df["product"].map({name: 1 << i for i, name in enumerate(names)})
    baskets = bit.groupby([df["invoice_no"], df["product"]]).first().groupby("invoice_no").sum()
    by_month = df.pivot_table(index="product", columns=df["invoice_date"].dt.strftime("%Y-%m"),
                              values="revenue", aggfunc="sum", fill_value=0)
    return {
        "products": [{"name": r.product, "price": PRODUCTS[r.product], "units": int(r.units),
                      "revenue": round(r.revenue, 2),
                      "monthly": by_month.loc[r.product, monthly["month"]].round(2).tolist()}
                     for r in top.itertuples()],
        "baskets": baskets.astype(int).tolist(),
        "months": monthly["month"].tolist(),
        "revenue": monthly["revenue"].tolist(),
        "orders": monthly["orders"].astype(int).tolist(),
        "segments": SEGMENTS,
        "customers": [[int(c.recency), int(c.frequency), round(c.monetary, 2), SEGMENTS.index(c.segment)]
                      for c in customers.itertuples()],
        "quality": {k: int(v) for k, v in report.items()},
    }


def build(data: dict, root: Path) -> Path:
    page = (root / "dashboard.html").read_text(encoding="utf-8")
    out = root / "site" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page.replace("__DATA__", json.dumps(data, separators=(",", ":"))), encoding="utf-8")
    return out
