# Pure EL Compat Module
# Cross-version compatibility utilities

def py_version():
    py = py_import("sys")
    return str(py.version_info.major) + "." + str(py.version_info.minor)

def is_py3():
    py = py_import("sys")
    return py.version_info.major >= 3

def has_feature(name):
    features = {"fstrings": true, "match_case": true, "async": true,
                "generators": true, "walrus": true, "bitwise": true,
                "exception_groups": true, "bytes": true}
    if name in features:
        return features[name]
    return false

def el_version():
    return "0.2.0.dev0"

def ensure_list(val):
    if type(val) == "list":
        return val
    return [val]

def ensure_dict(val):
    if type(val) == "dict":
        return val
    return {}

def to_int(val, default=0):
    try:
        return int(val)
    except e:
        return default

def to_float(val, default=0.0):
    try:
        return float(val)
    except e:
        return default

def to_str(val, default=""):
    return str(val)

def to_bool(val):
    return bool(val)
