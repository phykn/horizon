"""SKU normalization shared by all summarize implementations."""
import csv
import os
import re
import unicodedata
from functools import lru_cache

_ALIAS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sku_aliases.csv")
_SEP = re.compile(r"[\s_\-./]+")
_SHAPE = re.compile(r"^([A-Z]{2})-?(\d{4})(L?)$")


def _load_aliases():
    with open(_ALIAS_PATH, newline="") as f:
        return {r["legacy_sku"]: r["sku"] for r in csv.DictReader(f)}


_ALIASES = _load_aliases()


@lru_cache(maxsize=None)
def normalize_sku(raw):
    """Map a raw SKU string from the export to its canonical catalog code."""
    s = unicodedata.normalize("NFKC", raw).strip().upper()
    s = _SEP.sub("-", s)
    m = _SHAPE.match(s)
    if not m:
        raise ValueError(f"bad SKU: {raw!r}")
    code = f"{m.group(1)}-{m.group(2)}{m.group(3)}"
    return _ALIASES.get(code, code)
