"""Turn bookings into a printed schedule."""

from rooms.times import format_length, format_time


def booked_minutes(room_bookings):
    """Return the total time booked in one room."""
    return sum(booking["end"] - booking["start"] for booking in room_bookings)


def format_booking(booking):
    """Return one booking as a line of text."""
    start = format_time(booking["start"])
    end = format_time(booking["end"])
    return f"  {start}-{end} {booking['name']}"


def format_schedule(rooms, refused):
    """Build the whole schedule as text."""
    lines = []
    for room in sorted(rooms):
        room_bookings = sorted(rooms[room], key=lambda booking: booking["start"])
        lines.append(f"{room} ({format_length(booked_minutes(room_bookings))})")
        lines += [format_booking(booking) for booking in room_bookings]
    lines.append("refused")
    lines += [f"  {text}" for text in refused or ["none"]]
    return "\n".join(lines)
