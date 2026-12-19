import argparse

import pandas as pd

from .summarize import summarize


def main():
    ap = argparse.ArgumentParser(prog="skuagg")
    ap.add_argument("paths", nargs="+", help="order-line export files (.csv or .csv.gz)")
    ap.add_argument("-o", "--out", default="-", help="output CSV path (default: stdout)")
    a = ap.parse_args()
    rows = summarize(a.paths)
    df = pd.DataFrame(rows, columns=["sku", "orders", "units", "revenue_cents"])
    df["revenue"] = (df["revenue_cents"] / 100).map("{:.2f}".format)
    df = df.drop(columns="revenue_cents")
    if a.out == "-":
        print(df.to_csv(index=False), end="")
    else:
        df.to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
