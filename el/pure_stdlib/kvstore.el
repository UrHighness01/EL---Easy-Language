# Pure EL Key-Value Store Module — persistent dict-like storage

def create():
    return {"__type__": "kvstore", "_data": {}, "_count": 0}

def put(store, key, value):
    k = str(key)
    if k not in store["_data"]:
        store["_count"] = store["_count"] + 1
    store["_data"][k] = value

def get(store, key, default=null):
    k = str(key)
    if k in store["_data"]:
        return store["_data"][k]
    return default

def delete(store, key):
    k = str(key)
    if k in store["_data"]:
        new_data = {}
        for k2 in store["_data"]:
            if k2 != k:
                new_data[k2] = store["_data"][k2]
        store["_data"] = new_data
        store["_count"] = store["_count"] - 1

def has(store, key):
    return str(key) in store["_data"]

def size(store):
    return store["_count"]

def clear(store):
    store["_data"] = {}
    store["_count"] = 0

def keys(store):
    result = []
    for k in store["_data"]:
        result = append(result, k)
    return result

def values(store):
    result = []
    for k in store["_data"]:
        result = append(result, store["_data"][k])
    return result

def items(store):
    result = []
    for k in store["_data"]:
        result = append(result, [k, store["_data"][k]])
    return result

def update(store, other):
    for k in other["_data"]:
        if k not in store["_data"]:
            store["_count"] = store["_count"] + 1
        store["_data"][k] = other["_data"][k]

def copy(store):
    new_s = create()
    for k in store["_data"]:
        new_s["_data"][k] = store["_data"][k]
    new_s["_count"] = store["_count"]
    return new_s
