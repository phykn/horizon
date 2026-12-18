from src.invoice import invoice_total, line_total


def test_line_total():
    assert line_total(10.0, 3) == 30.0


def test_invoice_rounds_each_line_to_cents():
    # Finance rule: each line is rounded to cents before tax (see docs/rounding.md).
    lines = [dict(price=0.335, qty=1), dict(price=0.335, qty=1), dict(price=0.335, qty=1)]
    assert invoice_total(lines, tax_rate=0.0) == 1.02


def test_discount():
    assert invoice_total([dict(price=100.0, qty=1, discount=0.15)], tax_rate=0.1) == 93.5
