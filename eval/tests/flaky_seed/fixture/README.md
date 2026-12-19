# stockroom

Order reservation service for the office-supplies shop. Orders arrive from
three channels (`web`, `pos`, `marketplace`) and are reserved against stock by
a small pool of worker threads.

## Layout

- `stockroom/inventory.py` - stock levels and the `reserve()` operation
- `stockroom/dispatch.py` - fans orders out to worker threads
- `stockroom/pricing.py` - client for the pricing service (quotes per order)
- `stockroom/orders.py` - order model and JSONL loader
- `tests/` - unit tests (`unittest`, no extra packages)
- `tests/data/flash_sale_orders.jsonl` - a recorded batch from the last flash sale
- `ci/run.sh` - what CI runs on every push; `ci/history.csv` - recent CI runs

## Running tests

    make test

or directly:

    python3 -m unittest discover -s tests -v

Business rule: within one SKU, orders are served first come, first served
(submission order). When stock runs out, later orders are rejected.
