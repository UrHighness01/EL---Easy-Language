# Pure EL Option Module - Option/Optional type (Some/None)

def some(value):
    return {"_tag": "some", "value": value}

def none():
    return {"_tag": "none"}

def is_some(opt):
    return opt["_tag"] == "some"

def is_none(opt):
    return opt["_tag"] == "none"

def get(opt, default=null):
    if is_some(opt):
        return opt["value"]
    return default

def map(opt, fn):
    if is_some(opt):
        return some(fn(opt["value"]))
    return opt

def flat_map(opt, fn):
    if is_some(opt):
        return fn(opt["value"])
    return opt

def unwrap(opt):
    if is_some(opt):
        return opt["value"]
    raise "unwrap on none"

def unwrap_or(opt, default):
    if is_some(opt):
        return opt["value"]
    return default

def unwrap_or_else(opt, fn):
    if is_some(opt):
        return opt["value"]
    return fn()

def filter(opt, predicate):
    if is_some(opt) and predicate(opt["value"]):
        return opt
    return none()

def to_result(opt, error_msg="none value"):
    if is_some(opt):
        return {"_tag": "ok", "value": opt["value"]}
    return {"_tag": "err", "error": error_msg}
