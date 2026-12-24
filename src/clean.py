"""Clean and validate raw transactions, and report what was removed."""
import pandas as pd

from src.generate_data import PRODUCTS

CANONICAL = {name.lower(): name for name in PRODUCTS}


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = raw.copy()
    report = {"rows_in": len(df)}

    df["product"] = df["product"].str.strip().str.lower().map(CANONICAL)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")

    steps = [
        ("duplicates", lambda d: ~d.duplicated()),
        ("missing_values", lambda d: d[["invoice_no", "invoice_date", "customer_id",
                                        "product"]].notna().all(axis=1)),
        ("returns", lambda d: d["quantity"] > 0),
        ("invalid_price", lambda d: d["unit_price"] > 0),
    ]
    for name, keep in steps:
        before = len(df)
        df = df[keep(df)]
        report[f"removed_{name}"] = before - len(df)

    df = df.assign(revenue=(df["quantity"] * df["unit_price"]).round(2))
    report["rows_out"] = len(df)
    return df.reset_index(drop=True), report
