from solution import sum_evens


def test_normal_list():
    assert sum_evens([1, 2, 3, 4]) == 6


def test_empty_list():
    assert sum_evens([]) == 0
