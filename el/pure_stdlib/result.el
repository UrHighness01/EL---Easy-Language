# Pure EL Result Module - Result monad (Ok/Err pattern)

def ok(value):
    return {"_tag": "ok", "value": value}

def err(error_msg):
    return {"_tag": "err", "error": error_msg}

def is_ok(result):
    return result["_tag"] == "ok"

def is_err(result):
    return result["_tag"] == "err"

def get(result, default=null):
    if is_ok(result):
        return result["value"]
    return default

def get_error(result):
    if is_err(result):
        return result["error"]
    return null

def map(result, fn):
    if is_ok(result):
        return ok(fn(result["value"]))
    return result

def flat_map(result, fn):
    if is_ok(result):
        return fn(result["value"])
    return result

def map_error(result, fn):
    if is_err(result):
        return err(fn(result["error"]))
    return result

def unwrap(result):
    if is_ok(result):
        return result["value"]
    raise "unwrap on error: " + str(result["error"])

def unwrap_or(result, default):
    if is_ok(result):
        return result["value"]
    return default

def unwrap_or_else(result, fn):
    if is_ok(result):
        return result["value"]
    return fn(result["error"])

def and_then(result, fn):
    return flat_map(result, fn)

def or_else(result, fn):
    if is_err(result):
        return fn(result["error"])
    return result

def to_option(result):
    if is_ok(result):
        return {"_tag": "some", "value": result["value"]}
    return {"_tag": "none"}
