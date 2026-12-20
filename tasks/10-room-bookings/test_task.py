from main import main
from rooms.bookings import book_all
from rooms.times import format_time, parse_time


def printed(capsys, requests):
    main(requests)
    return capsys.readouterr().out.splitlines()


def test_full_schedule(capsys):
    requests = [
        "green 13:00 14:05 Ben",
        "blue 11:00 12:00 Chloe",
        "blue 9:00 10:30 Ana",
        "blue 11:30 12:30 Dev",
    ]
    assert printed(capsys, requests) == [
        "blue (2h 30m)",
        "  9:00-10:30 Ana",
        "  11:00-12:00 Chloe",
        "green (1h 5m)",
        "  13:00-14:05 Ben",
        "refused",
        "  blue 11:30 12:30 Dev",
    ]


def test_nothing_refused(capsys):
    assert printed(capsys, ["red 9:05 9:45 Eli"]) == [
        "red (0h 40m)",
        "  9:05-9:45 Eli",
        "refused",
        "  none",
    ]


def test_overlap_with_an_earlier_booking():
    requests = ["a 9:00 10:00 Ana", "a 14:00 15:00 Ben", "a 9:30 9:45 Chloe"]
    assert book_all(requests)[1] == ["a 9:30 9:45 Chloe"]


def test_bookings_can_touch():
    requests = ["a 9:00 10:00 Ana", "a 10:00 11:00 Ben", "a 8:00 9:00 Chloe"]
    assert book_all(requests)[1] == []


def test_different_rooms_do_not_clash():
    assert book_all(["a 9:00 10:00 Ana", "b 9:00 10:00 Ben"])[1] == []


def test_times():
    assert parse_time("9:05") == 545
    assert format_time(545) == "9:05"
