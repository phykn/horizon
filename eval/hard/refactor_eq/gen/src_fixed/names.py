"""Customer name normalisation."""
import unicodedata


def normalize_name(name: str) -> str:
    """Grouping key for a customer name: Unicode-normalised (NFKC) and case-folded."""
    return unicodedata.normalize("NFKC", name).casefold().strip() or "unknown"
