import asyncio


class PricingClient:
    """Async client for the pricing service.

    A cache miss is a round trip to the service; `latency` is its simulated
    duration in seconds (0 still yields to the event loop, like real I/O).
    """

    def __init__(self, prices, latency=0.0):
        self._prices = dict(prices)
        self.latency = latency
        self._cache = {}

    async def quote(self, sku, qty):
        """Quote is cached per (sku, qty); only a cache miss goes to the service."""
        hit = self._cache.get((sku, qty))
        if hit is not None:
            return hit
        await asyncio.sleep(self.latency)
        total = self._price(sku, qty)
        self._cache[(sku, qty)] = total
        return total

    def _price(self, sku, qty):
        unit = self._prices[sku]
        total = unit * qty
        if qty >= 10:
            total = round(total * 0.95, 2)
        return round(total, 2)
