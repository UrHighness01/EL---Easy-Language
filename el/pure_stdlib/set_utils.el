# Pure EL Set Module

def make(items):
    seen = {}
    result = []
    for x in items:
        if not (x in seen):
            seen[x] = true
            result = append(result, x)
    return result

def add(s, item):
    if not (item in s):
        s = append(s, item)
    return s

def remove(s, item):
    result = []
    for x in s:
        if x != item:
            result = append(result, x)
    return result

def has(s, item):
    i = 0
    while i < len(s):
        if s[i] == item:
            return true
        i = i + 1
    return false

def union(a, b):
    result = make(a)
    for x in b:
        if not (x in result):
            result = append(result, x)
    return result

def intersection(a, b):
    result = []
    for x in a:
        if not (x in result):
            for y in b:
                if x == y:
                    result = append(result, x)
                    break
    return result

def difference(a, b):
    result = []
    for x in a:
        if not (x in result):
            found = false
            for y in b:
                if x == y:
                    found = true
                    break
            if not found:
                result = append(result, x)
    return result

def subset(a, b):
    for x in a:
        found = false
        for y in b:
            if x == y:
                found = true
                break
        if not found:
            return false
    return true
