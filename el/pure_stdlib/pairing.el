# Pure EL Pairing Module — key-value pairing / Map utilities

def pairs_to_dict(pairs):
    d = {}
    i = 0
    while i < len(pairs):
        p = pairs[i]
        if type(p) == "list" and len(p) >= 2:
            d[p[0]] = p[1]
        i = i + 1
    return d

def dict_to_pairs(d):
    result = []
    for k in d:
        result = append(result, [k, d[k]])
    return result

def swap_keys_values(d):
    result = {}
    for k in d:
        result[d[k]] = k
    return result

def merge(dicts):
    result = {}
    i = 0
    while i < len(dicts):
        for k in dicts[i]:
            result[k] = dicts[i][k]
        i = i + 1
    return result

def pick(d, keys):
    result = {}
    for k in keys:
        if k in d:
            result[k] = d[k]
    return result

def omit(d, keys):
    skip = {}
    for k in keys:
        skip[k] = true
    result = {}
    for k in d:
        if not (k in skip):
            result[k] = d[k]
    return result
