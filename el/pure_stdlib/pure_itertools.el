# Advanced Collection Utilities
# Itertools-like functions for Python-style collection manipulation

def chain(iterables):
    result = []
    i = 0
    while i < len(iterables):
        iterable = iterables[i]
        j = 0
        while j < len(iterable):
            result = result + [iterable[j]]
            j = j + 1
        i = i + 1
    return result

def product(list1, list2):
    result = []
    i = 0
    while i < len(list1):
        j = 0
        while j < len(list2):
            pair = {}
            pair["first"] = list1[i]
            pair["second"] = list2[j]
            result = result + [pair]
            j = j + 1
        i = i + 1
    return result

def permutations(iterable, r=null):
    if r == null:
        r = len(iterable)

    if r > len(iterable):
        return []

    if r == 0:
        return [[]]

    result = []
    i = 0
    while i < len(iterable):
        elem = iterable[i]
        remaining = []
        j = 0
        while j < len(iterable):
            if j != i:
                remaining = remaining + [iterable[j]]
            j = j + 1

        smaller_perms = permutations(remaining, r - 1)
        j = 0
        while j < len(smaller_perms):
            result = result + [[elem] + smaller_perms[j]]
            j = j + 1
        i = i + 1

    return result

def combinations(iterable, r):
    n = len(iterable)
    if r > n or r < 0:
        return []

    if r == 0:
        return [[]]

    if r == n:
        copy = []
        k = 0
        while k < n:
            copy = copy + [iterable[k]]
            k = k + 1
        return [copy]

    result = []
    i = 0
    while i < n - r + 1:
        elem = iterable[i]
        remaining = []
        j = i + 1
        while j < n:
            remaining = remaining + [iterable[j]]
            j = j + 1

        smaller_combs = combinations(remaining, r - 1)
        j = 0
        while j < len(smaller_combs):
            result = result + [[elem] + smaller_combs[j]]
            j = j + 1
        i = i + 1

    return result

def combinations_with_replacement(iterable, r):
    n = len(iterable)
    if r < 0:
        return []

    if r == 0:
        return [[]]

    result = []
    i = 0
    while i < n:
        elem = iterable[i]
        remaining = []
        j = i
        while j < n:
            remaining = remaining + [iterable[j]]
            j = j + 1

        smaller_combs = combinations_with_replacement(remaining, r - 1)
        j = 0
        while j < len(smaller_combs):
            result = result + [[elem] + smaller_combs[j]]
            j = j + 1
        i = i + 1

    return result

def groupby(iterable, key_func):
    if len(iterable) == 0:
        return []

    groups = []
    current_key = key_func(iterable[0])
    current_group = [iterable[0]]

    i = 1
    while i < len(iterable):
        elem = iterable[i]
        elem_key = key_func(elem)

        if elem_key == current_key:
            current_group = current_group + [elem]
        else:
            group = {}
            group["key"] = current_key
            group["values"] = current_group
            groups = groups + [group]

            current_key = elem_key
            current_group = [elem]
        i = i + 1

    group = {}
    group["key"] = current_key
    group["values"] = current_group
    groups = groups + [group]

    return groups

def islice(iterable, start, stop=null):
    if stop == null:
        stop = start
        start = 0

    if start < 0:
        start = 0
    if stop < 0:
        stop = 0

    result = []
    i = start
    while i < stop and i < len(iterable):
        result = result + [iterable[i]]
        i = i + 1

    return result

def zip_lists(list1, list2):
    result = []
    min_len = len(list1)
    if len(list2) < min_len:
        min_len = len(list2)

    i = 0
    while i < min_len:
        pair = {}
        pair["first"] = list1[i]
        pair["second"] = list2[i]
        result = result + [pair]
        i = i + 1

    return result

def flatten(nested):
    result = []
    i = 0
    while i < len(nested):
        if type(nested[i]) == "list":
            j = 0
            while j < len(nested[i]):
                result = result + [nested[i][j]]
                j = j + 1
        else:
            result = result + [nested[i]]
        i = i + 1

    return result

def deep_flatten(nested):
    result = []
    i = 0
    while i < len(nested):
        if type(nested[i]) == "list":
            flattened = deep_flatten(nested[i])
            j = 0
            while j < len(flattened):
                result = result + [flattened[j]]
                j = j + 1
        else:
            result = result + [nested[i]]
        i = i + 1

    return result

def take(iterable, n):
    result = []
    i = 0
    while i < n and i < len(iterable):
        result = result + [iterable[i]]
        i = i + 1
    return result

def drop(iterable, n):
    if n < 0:
        n = 0
    result = []
    i = n
    while i < len(iterable):
        result = result + [iterable[i]]
        i = i + 1
    return result

def partition(predicate, iterable):
    true_list = []
    false_list = []

    i = 0
    while i < len(iterable):
        if predicate(iterable[i]):
            true_list = true_list + [iterable[i]]
        else:
            false_list = false_list + [iterable[i]]
        i = i + 1

    result = {}
    result["true"] = true_list
    result["false"] = false_list
    return result

def unique(iterable):
    seen = []
    result = []

    i = 0
    while i < len(iterable):
        elem = iterable[i]
        if not (elem in seen):
            seen = seen + [elem]
            result = result + [elem]
        i = i + 1

    return result
