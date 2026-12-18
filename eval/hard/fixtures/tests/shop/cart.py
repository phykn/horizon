from shop.pricing import apply_discount, coupon_value


class Cart:
    def __init__(self):
        self.items = []
        self.coupon = None

    def add(self, name, price, qty=1):
        self.items.append((name, price, qty))

    def use_coupon(self, code):
        self.coupon = code

    def subtotal(self):
        return sum(p * q for _, p, q in self.items)

    def total(self):
        total = 0
        for name, price, qty in self.items:
            line = price * qty
            if self.coupon:
                line = apply_discount(line, coupon_value(self.coupon))
            total += line
        if self.coupon:
            total = apply_discount(total, coupon_value(self.coupon))
        return round(total)
