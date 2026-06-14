# Pure EL Iterator Utilities Module

def take(items, n):
    result = []
    cnt = int(n)
    i = 0
    while i < cnt and i < len(items):
        result = append(result, items[i])
        i = i + 1
    return result

def drop(items, n):
    start = int(n)
    if start >= len(items):
        return []
    result = []
    i = start
    while i < len(items):
        result = append(result, items[i])
        i = i + 1
    return result

def take_while(items, pred):
    result = []
    i = 0
    while i < len(items) and pred(items[i]):
        result = append(result, items[i])
        i = i + 1
    return result

def drop_while(items, pred):
    i = 0
    while i < len(items) and pred(items[i]):
        i = i + 1
    result = []
    while i < len(items):
        result = append(result, items[i])
        i = i + 1
    return result

def enumerate(items):
    result = []
    i = 0
    while i < len(items):
        result = append(result, [i, items[i]])
        i = i + 1
    return result

def zip_lists(a, b):
    result = []
    n = len(a)
    if len(b) < n:
        n = len(b)
    i = 0
    while i < n:
        result = append(result, [a[i], b[i]])
        i = i + 1
    return result
