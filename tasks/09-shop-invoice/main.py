"""Print an invoice for an order."""

from invoice import build_invoice

SAMPLE_ORDER = [("pen", 12), ("BOOK", 2), ("clip", 15)]


def format_money(cents):
    """Turn cents into text such as "$4.99"."""
    return f"${cents // 100}.{cents % 100:02d}"


def main(order=SAMPLE_ORDER):
    invoice = build_invoice(order)
    for line in invoice["lines"]:
        print(f"{line['quantity']} x {line['name']}: {format_money(line['total'])}")
    print(f"Subtotal: {format_money(invoice['subtotal'])}")
    print(f"Tax: {format_money(invoice['tax'])}")
    print(f"Total: {format_money(invoice['total'])}")


if __name__ == "__main__":
    main()
