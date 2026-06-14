# Pure EL Enum Module — simple enum-like construct

def create(name, values):
    e = {}
    e["_name"] = str(name)
    e["_values"] = {}
    e["_by_val"] = {}
    i = 0
    while i < len(values):
        v = values[i]
        if type(v) == "dict" and "name" in v and "value" in v:
            e["_values"][v["name"]] = v["value"]
            e["_by_val"][str(v["value"])] = v["name"]
        elif type(v) == "str":
            e["_values"][v] = i
            e["_by_val"][str(i)] = v
        i = i + 1
    return e

def has(enum, name):
    return str(name) in enum["_values"]

def get(enum, name, default=null):
    if has(enum, name):
        return enum["_values"][str(name)]
    return default

def name_of(enum, value):
    k = str(value)
    if k in enum["_by_val"]:
        return enum["_by_val"][k]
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
