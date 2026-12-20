"""Convert between clock text and minutes since midnight."""


def parse_time(text):
    """Turn "9:05" into 545."""
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def format_time(minutes):
    """Turn 545 into "9:05"."""
    return f"{minutes // 60}:{minutes % 60}"


def format_length(minutes):
    """Turn 125 into "2h 5m"."""
    return f"{minutes // 60}h {minutes % 60}m"
