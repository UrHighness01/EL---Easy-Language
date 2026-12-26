# Pure EL json - drop-in-style replacement for Python's json module,
# backed by pure_json.el's hand-written recursive-descent parser/
# serializer (no Python FFI). Exposes Python's actual module/function
# names and default-argument signatures.

import pure_json

def _json_float_str(value):
    # Real Python's json.dumps emits the non-standard NaN/Infinity/
    # -Infinity literals for these (and its own loads() accepts them
    # back), rather than str()'s "nan"/"inf"/"-inf".
    if type(value) == "float":
        if value != value:
            return "NaN"
        if value == float("inf"):
            return "Infinity"
        if value == float("-inf"):
            return "-Infinity"
    return str(value)

def _json_key_str(k):
    ktype = type(k)
    if ktype == "str":
        return k
    if ktype == "bool":
        return "true" if k else "false"
    if ktype == "NoneType":
        return "null"
    return str(k)

def _dumps_compact(value, default=null, sort_keys=false, ensure_ascii=true):
    # Python's default dumps() separators are ", " and ": " (space after
    # comma/colon) even with no indent - pure_json.el's own no-indent
    # path omits that space, so reimplement the compact case here to
    # match Python's exact default output byte-for-byte.
    vtype = type(value)
    if vtype == "str":
        return pure_json.escape_string(value, ensure_ascii)
    elif vtype == "int" or vtype == "float":
        return _json_float_str(value)
    elif vtype == "bool":
        return "true" if value else "false"
    elif vtype == "NoneType":
        return "null"
    elif vtype == "list":
        parts = [_dumps_compact(v, default, sort_keys, ensure_ascii) for v in value]
        return "[" + ", ".join(parts) + "]"
    elif vtype == "dict":
        ks = sorted(keys(value)) if sort_keys else keys(value)
        # JSON object keys must be strings - real Python's json.dumps
        # coerces int/float/bool/None dict keys to their str() (e.g.
        # {1: "a"} -> {"1": "a"}) instead of raising, which
        # pure_json.escape_string's str-only assumption didn't handle.
        parts = [pure_json.escape_string(_json_key_str(k), ensure_ascii) + ": " + _dumps_compact(value[k], default, sort_keys, ensure_ascii) for k in ks]
        return "{" + ", ".join(parts) + "}"
    elif default is not null:
        return _dumps_compact(default(value), default, sort_keys, ensure_ascii)
    else:
        # vtype is a string for native types (e.g. "int") but the actual
        # ELClass object for instances of user-defined classes, since
        # type() returns the class itself rather than a name string in
        # that case - normalize to a name before concatenating.
        type_name = vtype if type(vtype) == "str" else vtype.__name__
        raise TypeError("Object of type " + type_name + " is not JSON serializable")

def dumps(obj, indent=null, default=null, sort_keys=false, ensure_ascii=true):
    if indent is null or indent == 0:
        return _dumps_compact(obj, default, sort_keys, ensure_ascii)
    return pure_json.dumps(obj, indent, sort_keys, ensure_ascii)

def _apply_object_hook(value, hook):
    # Approximates real Python's object_hook (called once per decoded
    # JSON object, innermost objects first) as a post-order walk over
    # the already-parsed result, rather than threading a callback
    # through pure_json.el's recursive-descent parser internals -
    # observably identical, since decoding naturally builds inner
    # objects before outer ones either way.
    if type(value) == "dict":
        processed = {k: _apply_object_hook(value[k], hook) for k in value}
        return hook(processed)
    if type(value) == "list":
        return [_apply_object_hook(v, hook) for v in value]
    return value

def loads(s, object_hook=null):
    result = pure_json.loads(s)
    if object_hook is not null:
        return _apply_object_hook(result, object_hook)
    return result

def dump(obj, fp, indent=null, default=null, sort_keys=false, ensure_ascii=true):
    fp.write(dumps(obj, indent, default, sort_keys, ensure_ascii))

def load(fp, object_hook=null):
    return loads(fp.read(), object_hook)

__all__ = ['dumps', 'loads', 'dump', 'load']
