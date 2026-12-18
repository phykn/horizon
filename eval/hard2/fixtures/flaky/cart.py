from catalog import CATALOG

_cache = {}


def get_item(sku):
    if sku not in _cache:
        _cache[sku] = CATALOG[sku]
    return _cache[sku]


def line_price(sku, qty, member=False):
    item = get_item(sku)
    if member:
        item["price"] = item["price"] * 0.9
    return round(item["price"] * qty, 2)


def cart_total(lines, member=False):
    return round(sum(line_price(sku, qty, member) for sku, qty in lines), 2)
