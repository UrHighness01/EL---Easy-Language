# Pure EL Enum Module — simple enum-like construct

def create(name, values):
    e = {}
    e["_name"] = str(name)
    e["_values"] = {}
    e["_by_val"] = []
    i = 0
    while i < len(values):
        v = values[i]
        if type(v) == "dict" and "name" in v and "value" in v:
            e["_values"][str(v["name"])] = v["value"]
            append(e["_by_val"], [v["value"], str(v["name"])])
        elif type(v) == "str":
            e["_values"][v] = i
            append(e["_by_val"], [i, v])
        i = i + 1
    return e

def has(enum, name):
    return name in enum["_values"]

def get(enum, name, default=null):
    if has(enum, name):
        return enum["_values"][name]
    return default

def name_of(enum, value):
    entries = enum["_by_val"]
    i = 0
    while i < len(entries):
        if entries[i][0] == value:
            return entries[i][1]
        i = i + 1
    return null

def names(enum):
    result = []
    for k in enum["_values"]:
        result = append(result, k)
    return result

def values(enum):
    result = []
    for k in enum["_values"]:
        result = append(result, enum["_values"][k])
    return result

def count(enum):
    cnt = 0
    for k in enum["_values"]:
        cnt = cnt + 1
    return cnt
