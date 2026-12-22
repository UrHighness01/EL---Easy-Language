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

def _is_int_text(s):
    if len(s) == 0:
        return false
    i = 0
    if s[0] == "-" or s[0] == "+":
        i = 1
    if i >= len(s):
        return false
    while i < len(s):
        if not isdigit(s[i]):
            return false
        i = i + 1
    return true

def _is_float_text(s):
    if len(s) == 0:
        return false
    i = 0
    if s[0] == "-" or s[0] == "+":
        i = 1
    if i >= len(s):
        return false
    seen_digit = false
    seen_dot = false
    while i < len(s):
        ch = s[i]
        if isdigit(ch):
            seen_digit = true
        elif ch == "." and not seen_dot:
            seen_dot = true
        else:
            return false
        i = i + 1
    return seen_digit

def to_int(val, default=0):
    vtype = type(val)
    if vtype == "int":
        return val
    if vtype == "float":
        return int(val)
    text = strip(str(val))
    if _is_int_text(text):
        return int(text)
    return default

def to_float(val, default=0.0):
    vtype = type(val)
    if vtype == "int" or vtype == "float":
        return float(val)
    text = strip(str(val))
    if _is_float_text(text) or _is_int_text(text):
        return float(text)
    return default

def to_str(val, default=""):
    return str(val)

def to_bool(val):
    return bool(val)
