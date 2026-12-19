"""Small number-parsing and sorting helpers.

We used to depend on Babel for parse_decimal() and locale-aware sorting of
merchant names; the prod image does not ship Babel, so this module keeps the
small subset we need.
"""
import os
import unicodedata

# (group separator, decimal separator) per language
_SYMBOLS = {
    "en": (",", "."),
    "ko": (",", "."),
    "ja": (",", "."),
    "de": (".", ","),
    "fr": ("\u202f", ","),
    "es": (".", ","),
}
_POSIX = "en_US_POSIX"


def default_locale(category="LC_NUMERIC"):
    """Locale name from the environment, POSIX lookup order."""
    for name in ("LC_ALL", category, "LANG"):
        value = os.environ.get(name)
        if not value:
            continue
        if value in ("C", "POSIX") or value.startswith("C."):
            return _POSIX
        return value.split(".")[0].split("@")[0]
    return _POSIX


def _symbols(locale):
    if locale == _POSIX:
        return None, "."
    return _SYMBOLS.get(locale.split("_")[0], (",", "."))


def parse_decimal(text, locale=None):
    """Parse a localized number string such as '1,234.50'."""
    group, decimal = _symbols(locale or default_locale("LC_NUMERIC"))
    s = text.strip()
    if group:
        s = s.replace(group, "")
    if decimal != ".":
        s = s.replace(decimal, ".")
    return float(s)


def sort_key(text, locale=None):
    """Collation key for display names."""
    if (locale or default_locale("LC_COLLATE")) == _POSIX:
        return text
    base = unicodedata.normalize("NFKD", text)
    base = "".join(c for c in base if not unicodedata.combining(c))
    return (base.casefold(), text)
