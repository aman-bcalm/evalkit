"""Decide which booking requests to accept."""

from rooms.times import parse_time


def parse_request(text):
    """Turn a request into a dictionary, with times in minutes."""
    room, start, end, name = text.split()
    return {
        "room": room,
        "start": parse_time(start),
        "end": parse_time(end),
        "name": name,
    }


def overlaps(first, second):
    """Return True if two bookings share any time."""
    return first["start"] < second["end"] and second["start"] < first["end"]


def is_free(room_bookings, booking):
    """Return True if the booking fits in with the room's other bookings."""
    if not room_bookings:
        return True
    return not overlaps(room_bookings[-1], booking)


def book_all(requests):
    """Handle every request. Return (bookings by room, refused requests)."""
    rooms = {}
    refused = []
    for text in requests:
        booking = parse_request(text)
        room_bookings = rooms.setdefault(booking["room"], [])
        if is_free(room_bookings, booking):
            room_bookings.append(booking)
        else:
            refused.append(text)
    return rooms, refused
