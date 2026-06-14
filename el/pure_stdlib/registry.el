# Pure EL Registry Module - hierarchical key-value store

def create():
    return {"_data": {}, "_children": {}}

def get(reg, key, default=null):
    if key in reg["_data"]:
        return reg["_data"][key]
    return default

def set(reg, key, value):
    reg["_data"][key] = value

def has(reg, key):
    return key in reg["_data"]

def delete(reg, key):
    if key in reg["_data"]:
        new_data = {}
        for k in reg["_data"]:
            if k != key:
                new_data[k] = reg["_data"][k]
        reg["_data"] = new_data

def keys(reg):
    result = []
    for k in reg["_data"]:
        result = append(result, k)
    return result

def values(reg):
    result = []
    for k in reg["_data"]:
        result = append(result, reg["_data"][k])
    return result

def items(reg):
    result = []
    for k in reg["_data"]:
        result = append(result, [k, reg["_data"][k]])
    return result

def child(reg, name):
    if not (name in reg["_children"]):
        reg["_children"][name] = create()
    return reg["_children"][name]

def clear(reg):
    reg["_data"] = {}
    reg["_children"] = {}

def size(reg):
    count = 0
    for k in reg["_data"]:
        count = count + 1
    return count
