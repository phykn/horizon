# orderstats

Monthly order reports for the online shop (web) and the wholesale channel.

Each export in `data/orders/` is one month of one channel (`YYYY-MM_web.csv`,
`YYYY-MM_wholesale.csv`). One row is one order line:

| column | meaning |
|---|---|
| order_id | order number (an order can have several lines) |
| order_date | YYYY-MM-DD |
| customer | customer name as entered in the POS / EDI system |
| sku, description | product |
| qty | units |
| unit_price | list price per unit |
| discount_pct | line discount in percent |
| status | `paid` or `refunded` |

A report shows the period, number of orders, number of customers, gross revenue
(paid lines only, each line rounded to the cent) and the top 10 customers by revenue.

## Usage

```
python3 -m orderstats data/sample_orders.csv   # print one report
python3 make_reports.py                         # write reports/<export>.txt for every export
python3 -m unittest                             # tests
```

`reports/` is generated output and is not tracked.
