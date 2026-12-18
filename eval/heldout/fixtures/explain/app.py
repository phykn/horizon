from lib.rate_limit import TokenBucket

limiter = TokenBucket(rate=0.5, capacity=3)


def handle(request):
    if not limiter.allow():
        return 429
    return 200
