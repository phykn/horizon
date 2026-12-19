import asyncio


class Dispatcher:
    """Reserve a batch of orders with a pool of async workers.

    Orders are sharded by SKU: every order for a given SKU goes to the same
    worker and is handled in submission order. Because each SKU is owned by
    exactly one worker, Inventory needs no locking and first-come-first-served
    holds per SKU.
    """

    def __init__(self, inventory, workers=3):
        self.inventory = inventory
        self.workers = workers

    def _shard(self, order):
        return hash(order.sku) % self.workers

    async def run(self, orders):
        queues = [[] for _ in range(self.workers)]
        for order in orders:
            queues[self._shard(order)].append(order)

        results = {}

        async def work(queue):
            for order in queue:
                results[order.order_id] = await self.inventory.reserve(order)

        await asyncio.gather(*(work(q) for q in queues))
        return [results[o.order_id] for o in orders]

    def run_sync(self, orders):
        return asyncio.run(self.run(orders))
