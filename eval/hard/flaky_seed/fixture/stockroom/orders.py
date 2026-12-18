import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    channel: str
    sku: str
    qty: int
    submitted_at: str


def load_orders(path):
    """Load orders from a JSONL file, in file (submission) order."""
    orders = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            orders.append(Order(rec["order_id"], rec["channel"], rec["sku"],
                                int(rec["qty"]), rec["submitted_at"]))
    return orders
