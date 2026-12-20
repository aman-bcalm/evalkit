from solution import count_words


def test_simple_text():
    assert count_words("red blue red") == {"red": 2, "blue": 1}


def test_ignores_case():
    assert count_words("The cat saw the dog") == {"the": 2, "cat": 1, "saw": 1, "dog": 1}


def test_removes_punctuation():
    assert count_words("Stop! Please, stop.") == {"stop": 2, "please": 1}


def test_any_whitespace():
    assert count_words("one  two\none\ttwo") == {"one": 2, "two": 2}


def test_skips_punctuation_on_its_own():
    assert count_words("wait ... what ?") == {"wait": 1, "what": 1}


def test_empty_text():
    assert count_words("") == {}
