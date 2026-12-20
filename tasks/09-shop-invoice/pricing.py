"""Work out prices, discounts and tax. All amounts are in cents."""

BULK_QUANTITY = 10
BULK_DISCOUNT_PERCENT = 10
TAX_PERCENT = 8


def discount_percent(quantity):
    """Return the discount for buying this many of one product."""
    if quantity >= BULK_QUANTITY:
        return BULK_DISCOUNT_PERCENT
    return 0


def line_total(unit_cents, quantity):
    """Return the price of one invoice line after any discount."""
    percent_to_pay = 100 - discount_percent(quantity)
    return unit_cents * percent_to_pay // 100 * quantity


def tax_on(cents):
    """Return the tax on an amount."""
    return cents * TAX_PERCENT // 100
