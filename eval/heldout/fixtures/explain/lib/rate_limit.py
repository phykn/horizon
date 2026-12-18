import time


class TokenBucket:
    """Allow up to `rate` requests per second, with bursts up to `capacity`."""

    def __init__(self, rate, capacity, clock=time.monotonic):
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.clock = clock
        self.last = clock()

    def _refill(self):
        now = self.clock()
        elapsed = now - self.last
        added = int(elapsed * self.rate)
        if added:
            self.tokens = min(self.capacity, self.tokens + added)
            self.last = now

    def allow(self, cost=1):
        self._refill()
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False
