# Pure EL Stat Module — statistical utilities

def mean(lst):
    if len(lst) == 0:
        return 0.0
    total = 0
    i = 0
    while i < len(lst):
        total = total + lst[i]
        i = i + 1
    return float(total) / float(len(lst))

def median(lst):
    if len(lst) == 0:
        return 0.0
    sorted_lst = _sort(lst)
    n = len(sorted_lst)
    if n % 2 == 1:
        return float(sorted_lst[n // 2])
    return (float(sorted_lst[n // 2 - 1]) + float(sorted_lst[n // 2])) / 2.0

def mode(lst):
    if len(lst) == 0:
        return null
    freq = {}
    i = 0
    while i < len(lst):
        item = lst[i]
        if item in freq:
            freq[item] = freq[item] + 1
        else:
            freq[item] = 1
        i = i + 1
    max_count = 0
    result = null
    for k in freq:
        if freq[k] > max_count:
            max_count = freq[k]
            result = k
    return result

def stdev(lst):
    if len(lst) < 2:
        return 0.0
    m = mean(lst)
    total = 0.0
    i = 0
    while i < len(lst):
        d = float(lst[i]) - m
        total = total + d * d
        i = i + 1
    return sqrt(total / float(len(lst) - 1))

def variance(lst):
    if len(lst) < 2:
        return 0.0
    m = mean(lst)
    total = 0.0
    i = 0
    while i < len(lst):
        d = float(lst[i]) - m
        total = total + d * d
        i = i + 1
    return total / float(len(lst) - 1)

def range(lst):
    if len(lst) == 0:
        return 0.0
    mn = lst[0]
    mx = lst[0]
    i = 1
    while i < len(lst):
        if lst[i] < mn:
            mn = lst[i]
        if lst[i] > mx:
            mx = lst[i]
        i = i + 1
    return float(mx) - float(mn)

def min(lst):
    if len(lst) == 0:
        return null
    mn = lst[0]
    i = 1
    while i < len(lst):
        if lst[i] < mn:
            mn = lst[i]
        i = i + 1
    return mn

def max(lst):
    if len(lst) == 0:
        return null
    mx = lst[0]
    i = 1
    while i < len(lst):
        if lst[i] > mx:
            mx = lst[i]
        i = i + 1
    return mx

def _sort(lst):
    if len(lst) <= 1:
        return lst
    mid = len(lst) // 2
    left = _sort(lst[0:mid])
    right = _sort(lst[mid:])
    return _merge(left, right)

def _merge(a, b):
    result = []
    i = 0
    j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            result = append(result, a[i])
            i = i + 1
        else:
            result = append(result, b[j])
            j = j + 1
    while i < len(a):
        result = append(result, a[i])
        i = i + 1
    while j < len(b):
        result = append(result, b[j])
        j = j + 1
    return result
