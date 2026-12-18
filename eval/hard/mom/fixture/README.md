# shop-kpis

Order data and the monthly KPI report for the online grocery shop.

## Layout

- `data/orders.csv` - one row per order, July-October 2026, all sales channels.
  - `order_id` - internal id
  - `created_at` - order time, UTC
  - `channel` - `web`, `app`, or `marketplace` (orders placed through the partner marketplace)
  - `amount` - basket value in USD
  - `status` - `completed` or `cancelled`
  - `partner_order_id` - the marketplace partner's own reference (marketplace rows only)
- `report/monthly_kpis.py` - the monthly KPI report (completed orders, revenue, month over month). This is what goes on the dashboard.
- `etl/load_marketplace.py` - loader that pulls the partner marketplace feed into `orders.csv`.
- `notes/holidays.md` - public holidays.
- `CHANGELOG.md` - product and pipeline releases.

## Run

    python3 report/monthly_kpis.py
