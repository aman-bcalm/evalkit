import pytest

from invoice import build_invoice
from main import main
from pricing import line_total


def printed(capsys, order):
    main(order)
    return capsys.readouterr().out.splitlines()


def test_small_order(capsys):
    assert printed(capsys, [("pen", 2), ("BOOK", 1)]) == [
        "2 x Pen: $2.50",
        "1 x Notebook: $4.99",
        "Subtotal: $7.49",
        "Tax: $0.59",
        "Total: $8.08",
    ]


def test_order_with_discounts(capsys):
    assert printed(capsys, [("pen", 12), ("BOOK", 2), ("clip", 15)]) == [
        "12 x Pen: $13.50",
        "2 x Notebook: $9.98",
        "15 x Paper clip: $0.94",
        "Subtotal: $24.42",
        "Tax: $1.95",
        "Total: $26.37",
    ]


def test_discount_starts_at_ten():
    assert line_total(100, 9) == 900
    assert line_total(100, 10) == 900


def test_tax_uses_the_discounted_subtotal():
    invoice = build_invoice([("BOOK", 100)])
    assert invoice["subtotal"] == 44910
    assert invoice["tax"] == 3592


def test_unknown_product():
    with pytest.raises(KeyError):
        build_invoice([("CAR", 1)])
