from solution import apply_changes, find_reorders, main


def make_stock():
    return {
        "milk": {"count": 4, "minimum": 3},
        "apples": {"count": 5, "minimum": 10},
        "bread": {"count": 8, "minimum": 4},
    }


def report_lines(capsys, stock, changes):
    """Run main() and return the report as a list of lines without indentation."""
    main(stock, changes)
    return [line.strip() for line in capsys.readouterr().out.splitlines()]


def test_full_report(capsys):
    changes = ["receive apples 10", "sell apples 3", "sell bread 6", "sell milk 9"]
    assert report_lines(capsys, make_stock(), changes) == [
        "Stock",
        "apples: 12 (+7)",
        "bread: 2 (-6)",
        "milk: 4 (no change)",
        "Reorder",
        "bread: 2",
        "Rejected",
        "sell milk 9",
    ]


def test_report_with_no_changes(capsys):
    assert report_lines(capsys, {"tea": {"count": 3, "minimum": 1}}, []) == [
        "Stock",
        "tea: 3 (no change)",
        "Reorder",
        "none",
        "Rejected",
        "none",
    ]


def test_starting_stock_is_not_changed():
    stock = make_stock()
    main(stock, ["sell bread 6", "receive milk 1"])
    assert stock == make_stock()


def test_running_twice_gives_the_same_report(capsys):
    stock = make_stock()
    first = report_lines(capsys, stock, ["sell bread 2"])
    second = report_lines(capsys, stock, ["sell bread 2"])
    assert first == second


def test_unknown_item_is_rejected():
    final, rejected = apply_changes(make_stock(), ["receive cheese 2"])
    assert "cheese" not in final
    assert rejected == ["receive cheese 2"]


def test_can_sell_everything():
    final, rejected = apply_changes(make_stock(), ["sell milk 4"])
    assert final["milk"]["count"] == 0
    assert rejected == []


def test_reorder_amounts():
    assert find_reorders(make_stock()) == {"apples": 5}
