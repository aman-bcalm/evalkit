from solution import add_item


def test_adds_to_given_list():
    assert add_item(3, [1, 2]) == [1, 2, 3]


def test_returns_the_same_list_it_was_given():
    items = []
    assert add_item("a", items) is items
    assert items == ["a"]


def test_each_call_without_a_list_starts_fresh():
    assert add_item("a") == ["a"]
    assert add_item("b") == ["b"]
