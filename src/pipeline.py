"""Run the whole pipeline: generate, clean, load to SQL, analyse, chart, build the dashboard."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import create_engine

from src.analyse import basket_rules, rfm
from src.clean import clean
from src.dashboard import build, payload
from src.generate_data import generate

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"


def save_bar(series: pd.Series, title: str, filename: str, xlabel: str) -> None:
    fig, ax = plt.subplots(figsize=(9, 4.5))
    series.plot.barh(ax=ax, color="#2563eb")
    ax.set_title(f"{title} (synthetic data)", loc="left", fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES / filename, dpi=130)
    plt.close(fig)


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    df, report = clean(generate())

    engine = create_engine(f"sqlite:///{ROOT / 'retail.db'}")
    df.to_sql("sales", engine, if_exists="replace", index=False)
    queries = {
        name: pd.read_sql((ROOT / "sql" / f"{name}.sql").read_text(), engine)
        for name in ("monthly_revenue", "top_products")
    }

    customers = rfm(df)
    rules = basket_rules(df)

    # CSV outputs, ready to import into Power BI or Excel
    df.to_csv(REPORTS / "clean_sales.csv", index=False)
    customers.to_csv(REPORTS / "customer_segments.csv", index=False)
    rules.to_csv(REPORTS / "basket_rules.csv", index=False)
    for name, table in queries.items():
        table.to_csv(REPORTS / f"{name}.csv", index=False)

    monthly = queries["monthly_revenue"].set_index("month")["revenue"]
    save_bar(monthly.iloc[::-1], "Monthly revenue", "monthly_revenue.png", "RM")
    top = queries["top_products"].set_index("product")["revenue"]
    save_bar(top.iloc[::-1], "Revenue by product", "top_products.png", "RM")
    save_bar(customers["segment"].value_counts().iloc[::-1],
             "Customers by RFM segment", "segments.png", "Customers")

    page = build(payload(df, report, queries["monthly_revenue"], queries["top_products"], customers), ROOT)
    print(f"Wrote {page.relative_to(ROOT)}")

    print("Data quality report:", report)
    print(rules.head(8).to_string(index=False))


if __name__ == "__main__":
    main()
