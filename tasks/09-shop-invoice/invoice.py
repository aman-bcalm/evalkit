"""Build an invoice from an order."""

from catalog import find_product
from pricing import line_total, tax_on


def build_lines(order):
    """Turn (code, quantity) pairs into invoice lines."""
    lines = []
    for code, quantity in order:
        product = find_product(code)
        lines.append(
            {
                "name": product["name"],
                "quantity": quantity,
                "unit_cents": product["cents"],
                "total": line_total(product["cents"], quantity),
            }
        )
    return lines


def build_invoice(order):
    """Return the invoice lines with the subtotal, tax and total."""
    lines = build_lines(order)
    subtotal = sum(line["total"] for line in lines)
    tax = tax_on(sum(line["unit_cents"] * line["quantity"] for line in lines))
    return {"lines": lines, "subtotal": subtotal, "tax": tax, "total": subtotal + tax}
