"""Generate a synthetic retail transaction file with deliberate data-quality problems."""
from pathlib import Path

import numpy as np
import pandas as pd

PRODUCTS = {
    "Rice 5kg": 28.90, "Cooking Oil 2L": 15.50, "Sugar 1kg": 2.85, "Coffee": 12.40,
    "Tea Bags": 7.90, "Biscuits": 6.50, "Instant Noodles": 5.20, "Milk 1L": 7.30,
    "Bread": 4.00, "Eggs (10)": 6.80, "Notebook": 3.50, "Pen Set": 5.90,
}
# Pairs that are bought together more often than chance, planted on purpose
PAIRS = {"Bread": "Eggs (10)", "Coffee": "Biscuits", "Notebook": "Pen Set"}


def generate(n_orders: int = 6000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    names = list(PRODUCTS)
    start = pd.Timestamp("2025-01-01")
    rows = []
    for order in range(1, n_orders + 1):
        customer = f"C{rng.integers(1, 801):04d}"
        date = start + pd.Timedelta(days=int(rng.integers(0, 365)))
        basket = set(rng.choice(names, size=rng.integers(1, 5), replace=False).tolist())
        for first, second in PAIRS.items():
            if first in basket and rng.random() < 0.6:
                basket.add(second)
        for product in sorted(basket):
            rows.append((f"INV{order:06d}", date.strftime("%Y-%m-%d"), customer,
                         product, int(rng.integers(1, 4)), PRODUCTS[product]))
    df = pd.DataFrame(rows, columns=["invoice_no", "invoice_date", "customer_id",
                                     "product", "quantity", "unit_price"])

    # Inject the problems that the cleaning step has to handle
    picks = rng.choice(len(df), size=400, replace=False)
    df.loc[picks[:120], "customer_id"] = None                  # missing customer
    df.loc[picks[120:200], "quantity"] *= -1                   # returns
    df.loc[picks[200:260], "unit_price"] = 0                   # invalid price
    df.loc[picks[260:400], "product"] = "  " + df.loc[picks[260:400], "product"].str.upper()
    return pd.concat([df, df.sample(150, random_state=seed)], ignore_index=True)  # duplicates


if __name__ == "__main__":
    out = Path("data/raw/transactions.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    generate().to_csv(out, index=False)
    print(f"Wrote {out}")
