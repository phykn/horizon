def line_total(price, qty, discount=0.0):
    return price * qty * (1 - discount)


def invoice_total(lines, tax_rate):
    subtotal = sum(line_total(**l) for l in lines)
    return round(subtotal * (1 + tax_rate), 2)
