from solution import parse_duration


def test_single_unit():
    assert parse_duration("5s") == 5


def test_number_with_several_digits():
    assert parse_duration("90m") == 5400
    assert parse_duration("120s") == 120


def test_all_units():
    assert parse_duration("1h30m15s") == 5415


def test_empty_text():
    assert parse_duration("") == 0
