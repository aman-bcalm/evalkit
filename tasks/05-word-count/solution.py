def count_words(text):
    counts = {}
    for word in text.split(" "):
        word = word.strip(".,!?")
        if word in counts:
            counts[word] += 1
        else:
            counts[word] = 1
    return counts
