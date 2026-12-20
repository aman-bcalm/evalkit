"""Print a report of expenses, grouped by category."""

SAMPLE_LINES = [
    "# date, category, description, amount",
    "2026-01-05, travel, Train ticket, 42.50",
    "2026-01-06, Food, Team lunch, 31.20",
    "",
    "2026-01-08, travel, Train refund, -12.05",
    "2026-01-09, office, Notebooks, 8.99",
    "2026-01-10, food, Coffee, 4.75",
    "2026-01-11, office, Pen refund, -0.50",
]

REPORT_WIDTH = 30


def parse_amount(text):
    """Turn text such as "42.50" into a whole number of cents."""
    dollars, cents = text.strip().split(".")
    return int(dollars) * 100 + int(cents)


def parse_line(line):
    """Turn one expense line into a dictionary."""
    date, category, description, amount = line.split(",")
    return {
        "date": date.strip(),
        "category": category.strip().lower(),
        "description": description.strip(),
        "cents": parse_amount(amount),
    }


def parse_lines(lines):
    """Turn all the lines into expenses, skipping blank lines and comments."""
    expenses = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        expenses.append(parse_line(line))
    return expenses


def total_by_category(expenses):
    """Return a dictionary of category name to total cents."""
    totals = {}
    for expense in expenses:
        category = expense["category"]
        totals[category] = totals.get(category, 0) + expense["cents"]
    return totals


def count_refunds(expenses):
    """Return how many expenses are refunds."""
    return sum(1 for expense in expenses if expense["cents"] < 0)


def sort_totals(totals):
    """Return (category, cents) pairs, largest total first, then by name."""
    return sorted(totals.items(), key=lambda pair: (-pair[1], pair[0]))


def format_money(cents):
    """Turn cents into text such as "$42.50" or "-$3.25"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"


def format_row(label, value):
    """Put the label on the left and the value on the right."""
    return label + value.rjust(REPORT_WIDTH - len(label))


def format_report(expenses):
    """Build the whole report as text."""
    totals = total_by_category(expenses)
    rows = ["EXPENSE REPORT", "-" * REPORT_WIDTH]
    for category, cents in sort_totals(totals):
        rows.append(format_row(category, format_money(cents)))
    rows.append("-" * REPORT_WIDTH)
    rows.append(format_row("total", format_money(sum(totals.values()))))
    rows.append(format_row("refunds", str(count_refunds(expenses))))
    return "\n".join(rows)


def main(lines=SAMPLE_LINES):
    expenses = parse_lines(lines)
    print(format_report(expenses))


if __name__ == "__main__":
    main()
