#!/bin/sh
# Rolling 6-month SKU report, run nightly by the scheduler.
set -e
cd "$(dirname "$0")/.."
mkdir -p reports
python3 -m skuagg data/exports/orders_*.csv.gz -o reports/sku_summary.csv
