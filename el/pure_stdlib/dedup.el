# Pure EL Dedup Module - deduplication utilities

def unique(seq):
    seen = {}
    result = []
    i = 0
    while i < len(seq):
        item = seq[i]
        if not (item in seen):
            seen[item] = true
            result = append(result, item)
        i = i + 1
    return result

def unique_by(seq, fn):
    seen = {}
    result = []
    i = 0
    while i < len(seq):
        item = seq[i]
        key = fn(item)
        if not (key in seen):
            seen[key] = true
            result = append(result, item)
        i = i + 1
    return result

def duplicates(seq):
    seen = {}
    dups = []
    i = 0
    while i < len(seq):
        item = seq[i]
        if item in seen:
            dups = append(dups, item)
        else:
            seen[item] = true
        i = i + 1
    return dups

def frequencies(seq):
    freq = {}
    i = 0
    while i < len(seq):
        item = seq[i]
        if item in freq:
            freq[item] = freq[item] + 1
        else:
            freq[item] = 1
        i = i + 1
    return freq

def count_unique(seq):
    seen = {}
    i = 0
    while i < len(seq):
        item = seq[i]
        seen[item] = true
        i = i + 1
    count = 0
    for k in seen:
        count = count + 1
    return count

def compact(seq):
    result = []
    i = 0
    while i < len(seq):
        if seq[i] != null:
            result = append(result, seq[i])
        i = i + 1
    return result

def chunk(seq, size):
    result = []
    i = 0
    cs = int(size)
    if cs <= 0:
        raise ValueError("chunk size must be positive")
    while i < len(seq):
        end = i + cs
        if end > len(seq):
            end = len(seq)
        result = append(result, seq[i:end])
        i = end
    return result

def flatten_once(seq):
    result = []
    i = 0
    while i < len(seq):
        item = seq[i]
        if type(item) == "list":
            j = 0
            while j < len(item):
                result = append(result, item[j])
                j = j + 1
        else:
            result = append(result, item)
        i = i + 1
    return result
