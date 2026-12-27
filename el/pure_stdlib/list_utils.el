# Pure EL List Utilities Module

def flatten(lst):
    result = []
    i = 0
    while i < len(lst):
        item = lst[i]
        if type(item) == "list":
            inner = flatten(item)
            j = 0
            while j < len(inner):
                result = append(result, inner[j])
                j = j + 1
        else:
            result = append(result, item)
        i = i + 1
    return result

def unique(lst):
    seen = {}
    result = []
    i = 0
    while i < len(lst):
        item = lst[i]
        if not (item in seen):
            seen[item] = true
            result = append(result, item)
        i = i + 1
    return result

def intersection(a, b):
    b_set = {}
    i = 0
    while i < len(b):
        b_set[b[i]] = true
        i = i + 1
    result = []
    i = 0
    while i < len(a):
        if a[i] in b_set:
            result = append(result, a[i])
        i = i + 1
    return unique(result)

def difference(a, b):
    b_set = {}
    i = 0
    while i < len(b):
        b_set[b[i]] = true
        i = i + 1
    result = []
    i = 0
    while i < len(a):
        if not (a[i] in b_set):
            result = append(result, a[i])
        i = i + 1
    return unique(result)

def union(a, b):
    all_items = []
    i = 0
    while i < len(a):
        all_items = append(all_items, a[i])
        i = i + 1
    i = 0
    while i < len(b):
        all_items = append(all_items, b[i])
        i = i + 1
    return unique(all_items)

def chunk(lst, size):
    result = []
    i = 0
    sz = int(size)
    while i < len(lst):
        end = i + sz
        if end > len(lst):
            end = len(lst)
        result = append(result, lst[i:end])
        i = end
    return result
