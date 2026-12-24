import pandas as pd

from src.analyse import basket_rules, rfm
from src.clean import clean
from src.dashboard import payload
from src.generate_data import generate


def raw_rows(*rows):
    cols = ["invoice_no", "invoice_date", "customer_id", "product", "quantity", "unit_price"]
    return pd.DataFrame(rows, columns=cols)


def test_clean_removes_each_kind_of_bad_row():
    good = ("INV1", "2025-01-01", "C1", "  BREAD", 2, 4.0)
    df, report = clean(raw_rows(
        good, good,
        ("INV2", "2025-01-02", None, "Bread", 1, 4.0),
        ("INV3", "2025-01-03", "C1", "Bread", -1, 4.0),
        ("INV4", "2025-01-04", "C1", "Bread", 1, 0.0),
    ))
    assert len(df) == 1
    assert df.loc[0, "product"] == "Bread"
    assert df.loc[0, "revenue"] == 8.0
    assert report["removed_duplicates"] == 1
    assert report["removed_missing_values"] == 1
    assert report["removed_returns"] == 1
    assert report["removed_invalid_price"] == 1


def test_rfm_has_one_row_per_customer_and_keeps_revenue():
    df, _ = clean(generate(n_orders=500))
    table = rfm(df)
    assert len(table) == df["customer_id"].nunique()
    assert round(table["monetary"].sum(), 2) == round(df["revenue"].sum(), 2)


def test_basket_analysis_recovers_a_planted_pair():
    df, _ = clean(generate())
    rules = basket_rules(df)
    pairs = set(zip(rules["antecedents"], rules["consequents"]))
    assert ("Bread", "Eggs (10)") in pairs


def test_dashboard_data_matches_the_analysis():
    df, report = clean(generate())
    top = (df.groupby("product").agg(units=("quantity", "sum"), revenue=("revenue", "sum"))
           .sort_values("revenue", ascending=False).reset_index())
    monthly = (df.groupby(df["invoice_date"].dt.strftime("%Y-%m"))
               .agg(revenue=("revenue", "sum"), orders=("invoice_no", "nunique"))
               .rename_axis("month").reset_index())
    data = payload(df, report, monthly, top, rfm(df))

    names = [p["name"] for p in data["products"]]
    bread, eggs = 1 << names.index("Bread"), 1 << names.index("Eggs (10)")
    has_bread = [b for b in data["baskets"] if b & bread]
    confidence = sum(1 for b in has_bread if b & eggs) / len(has_bread)
    rules = basket_rules(df).set_index(["antecedents", "consequents"])
    assert abs(confidence - rules.loc[("Bread", "Eggs (10)"), "confidence"]) < 1e-9

    assert len(data["baskets"]) == df["invoice_no"].nunique()
    total = df["revenue"].sum()
    assert abs(sum(c[2] for c in data["customers"]) - total) < 0.01
    assert abs(sum(sum(p["monthly"]) for p in data["products"]) - total) < 0.01
