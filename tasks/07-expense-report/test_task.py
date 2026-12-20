from solution import format_money, main, parse_lines, total_by_category


def report_values(capsys, lines):
    """Run main() and return the report rows as {label: value}."""
    main(lines)
    rows = [row.split() for row in capsys.readouterr().out.splitlines()]
    return {row[0]: row[1] for row in rows if len(row) == 2 and row[0] != "EXPENSE"}


def test_report_without_refunds(capsys):
    lines = ["2026-01-01, food, Lunch, 10.05", "2026-01-02, Food, Tea, 2.00"]
    assert report_values(capsys, lines) == {
        "food": "$12.05",
        "total": "$12.05",
        "refunds": "0",
    }


def test_report_with_refund(capsys):
    lines = ["2026-01-01, travel, Train, 42.50", "2026-01-02, travel, Refund, -12.05"]
    assert report_values(capsys, lines) == {
        "travel": "$30.45",
        "total": "$30.45",
        "refunds": "1",
    }


def test_refund_smaller_than_one_dollar(capsys):
    lines = ["2026-01-01, office, Pens, 8.99", "2026-01-02, office, Refund, -0.50"]
    assert report_values(capsys, lines) == {
        "office": "$8.49",
        "total": "$8.49",
        "refunds": "1",
    }


def test_negative_total(capsys):
    lines = ["2026-01-01, food, Refund, -3.25"]
    assert report_values(capsys, lines)["total"] == "-$3.25"


def test_largest_category_comes_first(capsys):
    main(["d, b, x, 1.00", "d, a, x, 1.00", "d, c, x, 5.00"])
    rows = capsys.readouterr().out.splitlines()
    assert [row.split()[0] for row in rows[2:5]] == ["c", "a", "b"]


def test_skips_blank_lines_and_comments():
    assert parse_lines(["", "# a comment", "   "]) == []


def test_totals_are_in_cents():
    expenses = parse_lines(["d, food, Lunch, 10.05", "d, food, Refund, -1.10"])
    assert total_by_category(expenses) == {"food": 895}


def test_format_money():
    assert format_money(1205) == "$12.05"
    assert format_money(-5) == "-$0.05"
