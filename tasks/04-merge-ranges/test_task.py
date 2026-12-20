from solution import merge_ranges


def test_overlapping_ranges():
    assert merge_ranges([[1, 3], [2, 5], [8, 9]]) == [[1, 5], [8, 9]]


def test_any_order():
    assert merge_ranges([[8, 9], [2, 5], [1, 3]]) == [[1, 5], [8, 9]]


def test_touching_ranges():
    assert merge_ranges([[1, 2], [2, 4]]) == [[1, 4]]


def test_range_inside_another():
    assert merge_ranges([[1, 10], [2, 3]]) == [[1, 10]]


def test_input_is_not_changed():
    ranges = [[1, 3], [2, 5]]
    merge_ranges(ranges)
    assert ranges == [[1, 3], [2, 5]]


def test_empty_list():
    assert merge_ranges([]) == []
