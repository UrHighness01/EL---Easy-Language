# Pure EL Timed Cache Module — cache with TTL

def create(ttl=60):
    return {"_data": {}, "_ttl": float(ttl)}

def put(cache, key, value):
    cache["_data"][str(key)] = {"value": value, "time": time_now()}

def get(cache, key, default=null):
    k = str(key)
    if k in cache["_data"]:
        entry = cache["_data"][k]
        if time_now() - entry["time"] < cache["_ttl"]:
            return entry["value"]
    return default

def has(cache, key):
    # Must check presence/expiry directly rather than comparing
    # get()'s return value against null - a value explicitly cached
    # as null (via put(cache, key, null)) is a live, unexpired entry
    # and should report present, but `get(...) != null` would wrongly
    # say it's missing since the "not found" sentinel is also null.
    k = str(key)
    if k in cache["_data"]:
        entry = cache["_data"][k]
        if time_now() - entry["time"] < cache["_ttl"]:
            return true
    return false

def clear(cache):
    cache["_data"] = {}

def cleanup(cache):
    now = time_now()
    new_data = {}
    for k in cache["_data"]:
        if now - cache["_data"][k]["time"] < cache["_ttl"]:
            new_data[k] = cache["_data"][k]
    cache["_data"] = new_data
