def parse_duration(text):
    seconds_per_unit = {"h": 3600, "m": 60, "s": 1}
    total = 0
    number = 0
    for character in text:
        if character.isdigit():
            number = number + int(character)
        else:
            total += number * seconds_per_unit[character]
    return total
