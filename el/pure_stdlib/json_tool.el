# EL JSON Tool
# A command-line JSON manipulation tool written entirely in pure EL
#
# Usage: print formatted JSON, extract paths, merge objects
#
#   import json_tool
#   json_tool.pretty(data, 2)
#   json_tool.flatten(data)
#   json_tool.merge(a, b)

import pure_json

def pretty(data, indent=2):
    return pure_json.dumps(data, indent)

def flatten(obj, prefix=""):
    result = {}
    for k in obj:
        full_key = prefix + str(k)
        v = obj[k]
        if type(v) == "dict":
            nested = flatten(v, full_key + ".")
            for nk in nested:
                result[nk] = nested[nk]
        else:
            result[full_key] = v
    return result

def merge(a, b):
    result = {}
    for k in a:
        result[k] = a[k]
    for k in b:
        result[k] = b[k]
    return result

def validate(text):
    try:
        v = pure_json.loads(text)
        return true
    except e:
        return false

def keys_count(obj):
    count = 0
    for k in obj:
        count = count + 1
    return count

def search(obj, target_key):
    results = []
    for k in obj:
        if k == target_key:
            results = append(results, obj[k])
        if type(obj[k]) == "dict":
            found = search(obj[k], target_key)
            i = 0
            while i < len(found):
                results = append(results, found[i])
                i = i + 1
    return results
