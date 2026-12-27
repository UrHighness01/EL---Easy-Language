# Pure EL Pretty-Print Module
# Pretty-print data structures without Python FFI
#
# API:
#   pretty.pprint(obj, indent=0)
#   pretty.format(obj, indent=2) -> string
#   pretty.json_like(obj) -> formatted JSON-like string

def _repeat(s, n):
    result = ""
    i = 0
    while i < n:
        result = result + s
        i = i + 1
    return result

def format(obj, indent=2, depth=0):
    pad = _repeat(" ", depth * indent)
    inner_pad = _repeat(" ", (depth + 1) * indent)

    t = type(obj)
    if t == "str":
        return "\"" + obj + "\""
    if t == "int" or t == "float" or t == "bool":
        return str(obj)
    if obj == null:
        return "null"
    if t == "list":
        if len(obj) == 0:
            return "[]"
        items = []
        i = 0
        while i < len(obj):
            items = append(items, inner_pad + format(obj[i], indent, depth + 1))
            i = i + 1
        return "[\n" + join(items, ",\n") + "\n" + pad + "]"
    if t == "dict":
        if len(obj) == 0:
            return "{}"
        items = []
        for k in obj:
            items = append(items, inner_pad + str(k) + ": " + format(obj[k], indent, depth + 1))
        return "{\n" + join(items, ",\n") + "\n" + pad + "}"
    return str(obj)

def pprint(obj, indent=2):
    print(format(obj, indent, 0))

def short(obj, max_len=80):
    s = format(obj, 0, 0)
    if len(s) > max_len:
        if max_len <= 0:
            return ""
        if max_len <= 3:
            return s[0:max_len]
        s = s[0:max_len - 3] + "..."
    return s
