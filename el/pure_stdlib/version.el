# Pure EL Version Module
# Version string parsing and comparison without Python FFI
#
# API:
#   version.parse(s) -> list of parts
#   version.compare(a, b) -> -1, 0, 1
#   version.gt(a, b) / lt(a, b) / eq(a, b) / gte(a,b) / lte(a,b)
#   version.filter(versions, constraint) -> matching versions
#   version.sort(versions, reverse=false) -> sorted list
#   version.max(versions) -> highest version
#   version.min(versions) -> lowest version

def parse(s):
    v = str(s)
    result = []
    current = ""
    i = 0
    while i < len(v):
        ch = v[i]
        if ch == "." or ch == "-" or ch == "+" or ch == "_":
            if current != "":
                if isdigit(current):
                    result = append(result, int(current))
                else:
                    result = append(result, current)
                current = ""
            if ch == ".":
                pass
            elif ch == "-":
                result = append(result, "-")
            elif ch == "+":
                result = append(result, "+")
            elif ch == "_":
                result = append(result, "_")
        else:
            current = current + ch
        i = i + 1
    if current != "":
        if isdigit(current):
            result = append(result, int(current))
        else:
            result = append(result, current)
    return result

def compare(a, b):
    pa = parse(a)
    pb = parse(b)
    i = 0
    while i < len(pa) and i < len(pb):
        va = pa[i]
        vb = pb[i]
        if type(va) == "int" and type(vb) == "int":
            if va < vb:
                return -1
            if va > vb:
                return 1
        else:
            sa = str(va)
            sb = str(vb)
            if sa < sb:
                return -1
            if sa > sb:
                return 1
        i = i + 1
    if len(pa) < len(pb):
        return -1
    if len(pa) > len(pb):
        return 1
    return 0

def gt(a, b):
    return compare(a, b) > 0

def lt(a, b):
    return compare(a, b) < 0

def eq(a, b):
    return compare(a, b) == 0

def gte(a, b):
    return compare(a, b) >= 0

def lte(a, b):
    return compare(a, b) <= 0

def sort(versions, reverse=false):
    result = list(versions)
    n = len(result)
    i = 0
    while i < n:
        j = 0
        while j < n - i - 1:
            c = compare(result[j], result[j + 1])
            if (c > 0 and not reverse) or (c < 0 and reverse):
                tmp = result[j]
                result[j] = result[j + 1]
                result[j + 1] = tmp
            j = j + 1
        i = i + 1
    return result

def max(versions):
    if len(versions) == 0:
        return null
    best = versions[0]
    i = 1
    while i < len(versions):
        if compare(versions[i], best) > 0:
            best = versions[i]
        i = i + 1
    return best

def min(versions):
    if len(versions) == 0:
        return null
    best = versions[0]
    i = 1
    while i < len(versions):
        if compare(versions[i], best) < 0:
            best = versions[i]
        i = i + 1
    return best

def filter(versions, constraint):
    result = []
    i = 0
    while i < len(versions):
        if gte(versions[i], constraint):
            result = append(result, versions[i])
        i = i + 1
    return result
