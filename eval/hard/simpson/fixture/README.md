# shop-analytics

Web store traffic and orders, Aug 1 - Nov 30, 2026.

- `data/sessions.csv` - one row per web session. `channel` comes from UTM parameters / referrer
  on the session's first page (`search`, `social`, `email`; no UTM and no referrer = `direct`).
  `visitor_id` is the first-party cookie id.
- `data/orders.csv` - one row per order, with the `session_id` it was placed in.
- `report.py` - the weekly channel conversion report (`python3 report.py`).

Marketing is deciding whether to move budget between paid search and paid social.
