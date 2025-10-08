# Pure EL Counter implementation
# A dict subclass for counting hashable objects

def Counter(items):
    c = {"_counts": {}}
    if items:
        i = 0
        while i < len(items):
            increment(c, items[i])
            i = i + 1
    return c

def Counter_empty():
    return {"_counts": {}}

def increment(c, key):
    counts = c["_counts"]
    if key in keys(counts):
        counts[key] = counts[key] + 1
    else:
        counts[key] = 1

def get_count(c, key):
    counts = c["_counts"]
    if key in keys(counts):
        return counts[key]
    return 0

def set_count(c, key, value):
    c["_counts"][key] = value

def update_counts(c, items):
    i = 0
    while i < len(items):
        increment(c, items[i])
        i = i + 1

def most_common(c, n):
    counts = c["_counts"]
    items_list = []
    for key in keys(counts):
        append(items_list, [key, counts[key]])
    i = 0
    while i < len(items_list):
        j = i + 1
        while j < len(items_list):
            if items_list[j][1] > items_list[i][1]:
                temp = items_list[i]
                items_list[i] = items_list[j]
                items_list[j] = temp
            j = j + 1
        i = i + 1
    result = []
    i = 0
    while i < n and i < len(items_list):
        append(result, items_list[i])
        i = i + 1
    return result

def elements(c):
    result = []
    counts = c["_counts"]
    for key in keys(counts):
        count = counts[key]
        i = 0
        while i < count:
            append(result, key)
            i = i + 1
    return result

def total(c):
    result = 0
    counts = c["_counts"]
    for key in keys(counts):
        result = result + counts[key]
    return result

def clear_counter(c):
    c["_counts"] = {}

def copy_counter(c):
    new_c = Counter_empty()
    counts = c["_counts"]
    for key in keys(counts):
        new_c["_counts"][key] = counts[key]
    return new_c

def subtract_counts(c, other):
    if type(other) == "dict":
        other_counts = other["_counts"]
    else:
        other_counts = {}
        i = 0
        while i < len(other):
            key = other[i]
            if key in keys(other_counts):
                other_counts[key] = other_counts[key] + 1
            else:
                other_counts[key] = 1
            i = i + 1
    counts = c["_counts"]
    for key in keys(other_counts):
        if key in keys(counts):
            counts[key] = counts[key] - other_counts[key]
        else:
            counts[key] = -other_counts[key]

def counter_keys(c):
    return keys(c["_counts"])

def counter_values(c):
    return values(c["_counts"])

def counter_items(c):
    return items(c["_counts"])
