"""Customer name normalisation."""


def normalize_name(name: str) -> str:
    """Grouping key for a customer name: case- and whitespace-insensitive."""
    return " ".join(name.split()).lower() or "unknown"
