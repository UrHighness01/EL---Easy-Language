# Bloom Filter - Probabilistic data structure for set membership testing.
#
# A Bloom filter is a space-efficient probabilistic data structure that is used to test
# whether an element is a member of a set. False positive matches are possible, but false
# negatives are not. Elements can be added to the set, but not removed.
#
# Features:
# - Space-efficient membership testing
# - Configurable false positive rate
# - Multiple hash functions for accuracy
# - No false negatives
#
# Limitations:
# - Cannot remove elements
# - Small probability of false positives
# - Cannot iterate over elements

def create_bloom_filter(size, num_hashes):
    bits = []
    i = 0
    while i < size:
        bits = bits + [false]
        i = i + 1

    result = {}
    result["size"] = size
    result["num_hashes"] = num_hashes
    result["bits"] = bits
    result["count"] = 0
    return result

def _hash(value, seed, size):
    h = seed
    i = 0
    while i < len(value):
        char_code = 0
        c = value[i]
        if c == "a" or c == "A":
            char_code = 65
        elif c == "b" or c == "B":
            char_code = 66
        elif c == "c" or c == "C":
            char_code = 67
        elif c == "d" or c == "D":
            char_code = 68
        elif c == "e" or c == "E":
            char_code = 69
        elif c == "f" or c == "F":
            char_code = 70
        elif c == "g" or c == "G":
            char_code = 71
        elif c == "h" or c == "H":
            char_code = 72
        elif c == "i" or c == "I":
            char_code = 73
        elif c == "j" or c == "J":
            char_code = 74
        elif c == "k" or c == "K":
            char_code = 75
        elif c == "l" or c == "L":
            char_code = 76
        elif c == "m" or c == "M":
            char_code = 77
        elif c == "n" or c == "N":
            char_code = 78
        elif c == "o" or c == "O":
            char_code = 79
        elif c == "p" or c == "P":
            char_code = 80
        elif c == "q" or c == "Q":
            char_code = 81
        elif c == "r" or c == "R":
            char_code = 82
        elif c == "s" or c == "S":
            char_code = 83
        elif c == "t" or c == "T":
            char_code = 84
        elif c == "u" or c == "U":
            char_code = 85
        elif c == "v" or c == "V":
            char_code = 86
        elif c == "w" or c == "W":
            char_code = 87
        elif c == "x" or c == "X":
            char_code = 88
        elif c == "y" or c == "Y":
            char_code = 89
        elif c == "z" or c == "Z":
            char_code = 90
        elif c == "0":
            char_code = 48
        elif c == "1":
            char_code = 49
        elif c == "2":
            char_code = 50
        elif c == "3":
            char_code = 51
        elif c == "4":
            char_code = 52
        elif c == "5":
            char_code = 53
        elif c == "6":
            char_code = 54
        elif c == "7":
            char_code = 55
        elif c == "8":
            char_code = 56
        elif c == "9":
            char_code = 57
        elif c == " ":
            char_code = 32
        elif c == "-":
            char_code = 45
        elif c == "_":
            char_code = 95
        elif c == ".":
            char_code = 46
        elif c == "@":
            char_code = 64
        else:
            char_code = 42

        h = ((h * 31) + char_code) % size
        i = i + 1

    return h

def bloom_add(bf, value):
    i = 0
    while i < bf["num_hashes"]:
        hash_val = _hash(value, i * 17 + 13, bf["size"])
        bf["bits"][hash_val] = true
        i = i + 1

    bf["count"] = bf["count"] + 1

def bloom_contains(bf, value):
    i = 0
    while i < bf["num_hashes"]:
        hash_val = _hash(value, i * 17 + 13, bf["size"])
        if not bf["bits"][hash_val]:
            return false
        i = i + 1

    return true

def bloom_size(bf):
    return bf["count"]

def bloom_capacity(bf):
    return bf["size"]

def bloom_false_positive_rate(bf):
    if bf["count"] == 0:
        return 0.0

    m = bf["size"]
    k = bf["num_hashes"]
    n = bf["count"]

    prob_zero = 1.0 - (1.0 / m)

    exp = k * n
    prob_zero_after = prob_zero
    i = 1
    while i < exp:
        prob_zero_after = prob_zero_after * prob_zero
        i = i + 1

    prob_one = 1.0 - prob_zero_after

    result = prob_one
    i = 1
    while i < k:
        result = result * prob_one
        i = i + 1

    return result

def bloom_optimal_size(expected_items, false_positive_rate):
    if false_positive_rate <= 0.0 or false_positive_rate >= 1.0:
        return expected_items * 10

    log2_p = 0.0
    p = false_positive_rate
    while p < 1.0:
        log2_p = log2_p - 1.0
        p = p * 2.0

    size = -1.44 * expected_items * log2_p

    if size < expected_items:
        size = expected_items * 10

    return int(size)

def bloom_optimal_hashes(size, expected_items):
    if expected_items == 0:
        return 1

    ratio = size / expected_items
    k = int(0.7 * ratio)

    if k < 1:
        k = 1
    elif k > 20:
        k = 20

    return k
