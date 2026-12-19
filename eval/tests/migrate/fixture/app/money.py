"""Money helpers. Amounts are stored as integer minor units (ISO 4217)."""
from decimal import Decimal

# ISO 4217 minor units for the currencies we bill in.
MINOR_UNITS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0}

SYMBOLS = {"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3", "JPY": "\u00a5"}


def to_minor(major, currency):
    """Major units (e.g. Decimal('19.99') USD) -> integer minor units (1999)."""
    exp = MINOR_UNITS[currency]
    return int((Decimal(str(major)) * (10 ** exp)).to_integral_value())


def to_major(minor, currency):
    """Integer minor units -> Decimal major units."""
    exp = MINOR_UNITS[currency]
    return Decimal(int(minor)) / (10 ** exp)


def format_amount(minor, currency):
    exp = MINOR_UNITS[currency]
    major = to_major(minor, currency)
    return f"{SYMBOLS[currency]}{major:,.{exp}f}"
