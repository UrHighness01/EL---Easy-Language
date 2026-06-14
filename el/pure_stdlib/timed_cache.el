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
    return get(cache, key, null) != null

def clear(cache):
    cache["_data"] = {}

def cleanup(cache):
    now = time_now()
    new_data = {}
    for k in cache["_data"]:
        if now - cache["_data"][k]["time"] < cache["_ttl"]:
            new_data[k] = cache["_data"][k]
    cache["_data"] = new_data
