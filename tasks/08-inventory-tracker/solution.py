"""Apply changes to a shop's stock and print a summary."""

SAMPLE_STOCK = {
    "apples": {"count": 5, "minimum": 10},
    "bread": {"count": 8, "minimum": 4},
    "milk": {"count": 4, "minimum": 3},
}

SAMPLE_CHANGES = [
    "receive apples 10",
    "sell apples 3",
    "sell bread 6",
    "sell milk 9",
    "receive cheese 2",
]


def parse_change(text):
    """Split text such as "sell apples 3" into (action, item, amount)."""
    action, item, amount = text.split()
    return action, item, int(amount)


def is_allowed(stock, action, item, amount):
    """Return True if the change can be applied to the stock."""
    if item not in stock:
        return False
    if action == "sell" and amount > stock[item]["count"]:
        return False
    return True


def apply_change(stock, action, item, amount):
    """Update the count of one item."""
    if action == "receive":
        stock[item]["count"] += amount
    else:
        stock[item]["count"] -= amount


def apply_changes(start, changes):
    """Apply every change. Return (final stock, rejected changes)."""
    stock = dict(start)
    rejected = []
    for text in changes:
        action, item, amount = parse_change(text)
        if is_allowed(stock, action, item, amount):
            apply_change(stock, action, item, amount)
        else:
            rejected.append(text)
    return stock, rejected


def find_differences(start, final):
    """Return how much each item's count changed."""
    return {item: final[item]["count"] - start[item]["count"] for item in start}


def find_reorders(stock):
    """Return how many of each item are needed to get back to its minimum."""
    reorders = {}
    for item in sorted(stock):
        missing = stock[item]["minimum"] - stock[item]["count"]
        if missing > 0:
            reorders[item] = missing
    return reorders


def format_difference(difference):
    """Turn a number into text such as "+7", "-6" or "no change"."""
    if difference == 0:
        return "no change"
    return f"{difference:+d}"


def format_section(title, rows):
    """Return the title followed by its rows, or "none" if there are no rows."""
    return [title] + [f"  {row}" for row in rows or ["none"]]


def format_report(start, final, rejected):
    """Build the whole report as text."""
    differences = find_differences(start, final)
    stock_rows = [
        f"{item}: {final[item]['count']} ({format_difference(differences[item])})"
        for item in sorted(final)
    ]
    reorder_rows = [f"{item}: {n}" for item, n in find_reorders(final).items()]
    lines = format_section("Stock", stock_rows)
    lines += format_section("Reorder", reorder_rows)
    lines += format_section("Rejected", rejected)
    return "\n".join(lines)


def main(start=SAMPLE_STOCK, changes=SAMPLE_CHANGES):
    final, rejected = apply_changes(start, changes)
    print(format_report(start, final, rejected))


if __name__ == "__main__":
    main()
