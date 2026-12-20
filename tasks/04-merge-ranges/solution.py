def merge_ranges(ranges):
    merged = []
    for current in sorted(ranges):
        if merged and current[0] <= merged[-1][1]:
            merged[-1][1] = current[1]
        else:
            merged.append(current)
    return merged
