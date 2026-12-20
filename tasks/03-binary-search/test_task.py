from solution import find_index


def test_finds_every_position():
    nums = [1, 3, 5, 7, 9]
    for index, number in enumerate(nums):
        assert find_index(nums, number) == index


def test_single_item():
    assert find_index([4], 4) == 0


def test_missing_number():
    assert find_index([1, 3, 5], 4) == -1


def test_empty_list():
    assert find_index([], 1) == -1
