# Pure EL json - drop-in-style replacement for Python's json module,
# backed by pure_json.el's hand-written recursive-descent parser/
# serializer (no Python FFI). Exposes Python's actual module/function
# names and default-argument signatures.

import pure_json

def _dumps_compact(value, default=null):
    # Python's default dumps() separators are ", " and ": " (space after
    # comma/colon) even with no indent - pure_json.el's own no-indent
    # path omits that space, so reimplement the compact case here to
    # match Python's exact default output byte-for-byte.
    vtype = type(value)
    if vtype == "str":
        return pure_json.escape_string(value)
    elif vtype == "int" or vtype == "float":
        return str(value)
    elif vtype == "bool":
        return "true" if value else "false"
    elif vtype == "NoneType":
        return "null"
    elif vtype == "list":
        parts = [_dumps_compact(v, default) for v in value]
        return "[" + ", ".join(parts) + "]"
    elif vtype == "dict":
        parts = [pure_json.escape_string(k) + ": " + _dumps_compact(value[k], default) for k in value]
        return "{" + ", ".join(parts) + "}"
    elif default is not null:
        return _dumps_compact(default(value), default)
    else:
        # vtype is a string for native types (e.g. "int") but the actual
        # ELClass object for instances of user-defined classes, since
        # type() returns the class itself rather than a name string in
        # that case - normalize to a name before concatenating.
        type_name = vtype if type(vtype) == "str" else vtype.__name__
        raise TypeError("Object of type " + type_name + " is not JSON serializable")

def dumps(obj, indent=null, default=null):
    if indent is null or indent == 0:
        return _dumps_compact(obj, default)
    return pure_json.dumps(obj, indent)

def loads(s):
    return pure_json.loads(s)

def dump(obj, fp, indent=null, default=null):
    fp.write(dumps(obj, indent, default))

def load(fp):
    return loads(fp.read())

__all__ = ['dumps', 'loads', 'dump', 'load']
