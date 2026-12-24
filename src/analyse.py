"""RFM customer segmentation and market basket analysis."""
import pandas as pd
from mlxtend.frequent_patterns import association_rules, fpgrowth


def rfm(df: pd.DataFrame) -> pd.DataFrame:
    snapshot = df["invoice_date"].max() + pd.Timedelta(days=1)
    table = df.groupby("customer_id").agg(
        recency=("invoice_date", lambda s: (snapshot - s.max()).days),
        frequency=("invoice_no", "nunique"),
        monetary=("revenue", "sum"),
    )

    def score(column: str, higher_is_better: bool = True) -> pd.Series:
        pct = table[column].rank(pct=True, ascending=higher_is_better)
        return pd.cut(pct, [0, 1 / 3, 2 / 3, 1], labels=[1, 2, 3]).astype(int)

    r = score("recency", higher_is_better=False)
    f = score("frequency")
    m = score("monetary")
    table["segment"] = "Regular"
    table.loc[(r == 1) & (f + m <= 3), "segment"] = "Lapsed"
    table.loc[(r == 1) & (f + m >= 5), "segment"] = "At risk"
    table.loc[(r == 3) & (f + m >= 5), "segment"] = "Champions"
    return table.reset_index()


def basket_rules(df: pd.DataFrame, min_support: float = 0.02,
                 min_lift: float = 1.2) -> pd.DataFrame:
    baskets = pd.crosstab(df["invoice_no"], df["product"]) > 0
    itemsets = fpgrowth(baskets, min_support=min_support, use_colnames=True)
    rules = association_rules(itemsets, metric="lift", min_threshold=min_lift)
    for col in ("antecedents", "consequents"):
        rules[col] = rules[col].apply(lambda s: ", ".join(sorted(s)))
    cols = ["antecedents", "consequents", "support", "confidence", "lift"]
    return rules[cols].sort_values("lift", ascending=False).reset_index(drop=True)
