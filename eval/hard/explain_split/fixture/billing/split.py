"""Split an invoice amount across cost centers in proportion to weights."""
from decimal import Decimal, ROUND_FLOOR


def split_amount(total_cents, weights):
    """Return integer cent amounts, one per weight, that sum exactly to total_cents.

    Used for both charges (positive) and refunds (negative); a refund of an
    earlier charge must give back exactly what each cost center was charged.
    """
    if not weights:
        raise ValueError("weights must not be empty")
    if any(w < 0 for w in weights):
        raise ValueError("weights must be non-negative")
    weight_sum = sum(Decimal(str(w)) for w in weights)
    if weight_sum == 0:
        raise ValueError("weights must not all be zero")
    if isinstance(total_cents, float):
        total_cents = int(round(total_cents))

    sign = -1 if total_cents < 0 else 1
    remaining = abs(int(total_cents))

    exact = [Decimal(remaining) * Decimal(str(w)) / weight_sum for w in weights]
    shares = [int(e.to_integral_value(rounding=ROUND_FLOOR)) for e in exact]
    leftover = remaining - sum(shares)

    # Hand the leftover cents to the largest fractional parts; ties go to the
    # earlier cost center so the result never depends on dict/hash order.
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - shares[i]), i))
    for i in order[:leftover]:
        shares[i] += 1

    result = [sign * s for s in shares]
    assert sum(result) == total_cents
    return result
