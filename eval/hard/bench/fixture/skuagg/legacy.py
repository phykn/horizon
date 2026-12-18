"""Previous pandas implementation of summarize(), kept for comparison."""
import pandas as pd

from .sku import normalize_sku


def summarize(paths):
    """Return [(sku, orders, units, revenue_cents)] for status == "ok" lines, sorted by sku."""
    df = pd.concat(
        [pd.read_csv(p, dtype={"order_id": str, "sku": str, "status": str}) for p in paths],
        ignore_index=True,
    )
    df = df[df["status"] == "ok"]
    uniq = df["sku"].unique()
    df = df.assign(
        sku_n=df["sku"].map({u: normalize_sku(u) for u in uniq}),
        cents=(df["unit_price"] * 100).round().astype("int64") * df["qty"],
    )
    g = df.groupby("sku_n").agg(
        orders=("order_id", "nunique"), units=("qty", "sum"), revenue_cents=("cents", "sum")
    )
    return [(k, int(r.orders), int(r.units), int(r.revenue_cents)) for k, r in g.sort_index().iterrows()]
