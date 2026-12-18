from dataclasses import dataclass


def normalize_sku(sku):
    """Canonical SKU key: channels differ in case and stray whitespace."""
    return sku.strip().upper()


@dataclass(frozen=True)
class Result:
    order_id: str
    status: str          # "accepted" | "rejected"
    sku: str             # normalized
    qty: int
    price: float = 0.0
    reason: str = ""


class Inventory:
    def __init__(self, stock, pricing):
        self._stock = {normalize_sku(k): int(v) for k, v in stock.items()}
        self._pricing = pricing

    def level(self, sku):
        return self._stock.get(normalize_sku(sku), 0)

    def levels(self):
        return dict(self._stock)

    async def reserve(self, order):
        key = normalize_sku(order.sku)
        if key not in self._stock:
            return Result(order.order_id, "rejected", key, order.qty, reason="unknown sku")
        available = self._stock[key]
        if order.qty > available:
            return Result(order.order_id, "rejected", key, order.qty, reason="out of stock")
        price = await self._pricing.quote(key, order.qty)
        self._stock[key] = available - order.qty
        return Result(order.order_id, "accepted", key, order.qty, price=price)
