# skuagg

Summarizes order-line exports per SKU: distinct orders, units, and revenue for lines with status `ok`.
Raw SKU strings from the shop export are normalized to catalog codes (`skuagg/sku.py`, aliases in `data/sku_aliases.csv`).

```
python3 -m skuagg data/exports/orders_*.csv.gz -o reports/sku_summary.csv
```

`scripts/nightly.sh` produces the rolling 6-month report. `data/sample_orders.csv` is a small sample for quick runs.

Requires Python 3.10+ and pandas.
