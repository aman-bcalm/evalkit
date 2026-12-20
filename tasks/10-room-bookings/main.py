"""Book meeting rooms and print the schedule."""

from rooms.bookings import book_all
from rooms.schedule import format_schedule

SAMPLE_REQUESTS = [
    "blue 9:00 10:30 Ana",
    "green 13:00 14:05 Ben",
    "blue 11:00 12:00 Chloe",
    "blue 10:00 11:00 Dev",
]


def main(requests=SAMPLE_REQUESTS):
    rooms, refused = book_all(requests)
    print(format_schedule(rooms, refused))


if __name__ == "__main__":
    main()
