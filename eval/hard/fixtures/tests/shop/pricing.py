def apply_discount(price, percent):
    return price - price * (percent // 100)


def coupon_value(code):
    return {"WELCOME10": 10, "VIP20": 20}.get(code, 0)
