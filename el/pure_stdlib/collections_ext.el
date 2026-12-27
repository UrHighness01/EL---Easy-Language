# Pure EL Extended Collections Module

def group_by(seq, key_fn):
    result = {}
    i = 0
    while i < len(seq):
        item = seq[i]
        k = key_fn(item)
        if k in result:
            result[k] = append(result[k], item)
        else:
            result[k] = [item]
        i = i + 1
    return result

def partition(seq, predicate):
    passed = []
    failed = []
    i = 0
    while i < len(seq):
        item = seq[i]
        if predicate(item):
            passed = append(passed, item)
        else:
            failed = append(failed, item)
        i = i + 1
    return [passed, failed]

def take(seq, n):
    count = int(n)
    if count > len(seq):
        count = len(seq)
    result = []
    i = 0
    while i < count:
        result = append(result, seq[i])
        i = i + 1
    return result

def drop(seq, n):
    start = int(n)
    if start < 0:
        start = 0
    if start >= len(seq):
        return []
    result = []
    i = start
    while i < len(seq):
        result = append(result, seq[i])
        i = i + 1
    return result

def take_while(seq, predicate):
    result = []
    i = 0
    while i < len(seq) and predicate(seq[i]):
        result = append(result, seq[i])
        i = i + 1
    return result

def drop_while(seq, predicate):
    i = 0
    while i < len(seq) and predicate(seq[i]):
        i = i + 1
    result = []
    while i < len(seq):
        result = append(result, seq[i])
        i = i + 1
    return result

def zip_with(a, b, fn):
    n = len(a)
    if len(b) < n:
        n = len(b)
    result = []
    i = 0
    while i < n:
        result = append(result, fn(a[i], b[i]))
        i = i + 1
    return result
