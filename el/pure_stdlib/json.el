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

def _dumps_compact(value, default=null, sort_keys=false, ensure_ascii=true, item_sep=", ", key_sep=": ", allow_nan=true):
    # Python's default dumps() separators are ", " and ": " (space after
    # comma/colon) even with no indent - pure_json.el's own no-indent
    # path omits that space, so reimplement the compact case here to
    # match Python's exact default output byte-for-byte.
    vtype = type(value)
    if vtype == "str":
        return pure_json.escape_string(value, ensure_ascii)
    elif vtype == "int" or vtype == "float":
        if vtype == "float" and not allow_nan and (value != value or value == float("inf") or value == float("-inf")):
            raise ValueError("Out of range float values are not JSON compliant: " + str(value))
        return _json_float_str(value)
    elif vtype == "bool":
        return "true" if value else "false"
    elif vtype == "NoneType":
        return "null"
    elif vtype == "list":
        parts = [_dumps_compact(v, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan) for v in value]
        return "[" + item_sep.join(parts) + "]"
    elif vtype == "dict":
        ks = sorted(keys(value)) if sort_keys else keys(value)
        # JSON object keys must be strings - real Python's json.dumps
        # coerces int/float/bool/None dict keys to their str() (e.g.
        # {1: "a"} -> {"1": "a"}) instead of raising, which
        # pure_json.escape_string's str-only assumption didn't handle.
        parts = [pure_json.escape_string(_json_key_str(k), ensure_ascii) + key_sep + _dumps_compact(value[k], default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan) for k in ks]
        return "{" + item_sep.join(parts) + "}"
    elif default is not null:
        return _dumps_compact(default(value), default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan)
    else:
        # vtype is a string for native types (e.g. "int") but the actual
        # ELClass object for instances of user-defined classes, since
        # type() returns the class itself rather than a name string in
        # that case - normalize to a name before concatenating.
        type_name = vtype if type(vtype) == "str" else vtype.__name__
        raise TypeError("Object of type " + type_name + " is not JSON serializable")

def _dumps_pretty(value, unit, level, default=null, sort_keys=false, ensure_ascii=true, item_sep=",", key_sep=": ", allow_nan=true):
    # Indented output supporting both int and str indent units (CPython
    # allows indent="\t" etc.) and indent=0 (newlines, no indentation).
    vtype = type(value)
    if vtype == "str":
        return pure_json.escape_string(value, ensure_ascii)
    elif vtype == "int" or vtype == "float":
        if vtype == "float" and not allow_nan and (value != value or value == float("inf") or value == float("-inf")):
            raise ValueError("Out of range float values are not JSON compliant: " + str(value))
        return _json_float_str(value)
    elif vtype == "bool":
        return "true" if value else "false"
    elif vtype == "NoneType":
        return "null"
    elif vtype == "list":
        if len(value) == 0:
            return "[]"
        inner = "\n" + unit * (level + 1)
        parts = [_dumps_pretty(v, unit, level + 1, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan) for v in value]
        return "[" + inner + (item_sep + inner).join(parts) + "\n" + unit * level + "]"
    elif vtype == "dict":
        ks = sorted(keys(value)) if sort_keys else keys(value)
        if len(ks) == 0:
            return "{}"
        inner = "\n" + unit * (level + 1)
        parts = [pure_json.escape_string(_json_key_str(k), ensure_ascii) + key_sep + _dumps_pretty(value[k], unit, level + 1, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan) for k in ks]
        return "{" + inner + (item_sep + inner).join(parts) + "\n" + unit * level + "}"
    elif default is not null:
        return _dumps_pretty(default(value), unit, level, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan)
    else:
        type_name = vtype if type(vtype) == "str" else vtype.__name__
        raise TypeError("Object of type " + type_name + " is not JSON serializable")

def dumps(obj, indent=null, default=null, sort_keys=false, ensure_ascii=true, separators=null, allow_nan=true):
    if separators is not null:
        item_sep = separators[0]
        key_sep = separators[1]
    elif indent is not null:
        item_sep = ","
        key_sep = ": "
    else:
        item_sep = ", "
        key_sep = ": "
    if indent is null:
        return _dumps_compact(obj, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan)
    if type(indent) == "str":
        unit = indent
    else:
        unit = " " * indent
    return _dumps_pretty(obj, unit, 0, default, sort_keys, ensure_ascii, item_sep, key_sep, allow_nan)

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

def _apply_object_pairs_hook(value, hook):
    # Like _apply_object_hook, but the hook receives the list of
    # [key, value] pairs decoded for each object (innermost objects
    # first) - matching real json's object_pairs_hook, which takes
    # priority over object_hook when both are given.
    if type(value) == "dict":
        pairs = []
        for k in value:
            pairs = append(pairs, [k, _apply_object_pairs_hook(value[k], hook)])
        return hook(pairs)
    if type(value) == "list":
        return [_apply_object_pairs_hook(v, hook) for v in value]
    return value

def loads(s, object_hook=null, object_pairs_hook=null, parse_float=null, parse_int=null):
    if type(s) == "bytes" or type(s) == "bytearray":
        s = s.decode("utf-8-sig")
    elif type(s) != "str":
        t = type(s)
        tname = t if type(t) == "str" else t.__name__
        raise TypeError("the JSON object must be str, bytes or bytearray, not " + tname)
    result = pure_json.loads(s, parse_int, parse_float)
    if object_pairs_hook is not null:
        return _apply_object_pairs_hook(result, object_pairs_hook)
    if object_hook is not null:
        return _apply_object_hook(result, object_hook)
    return result

def dump(obj, fp, indent=null, default=null, sort_keys=false, ensure_ascii=true, separators=null, allow_nan=true):
    fp.write(dumps(obj, indent, default, sort_keys, ensure_ascii, separators, allow_nan))

def load(fp, object_hook=null, object_pairs_hook=null, parse_float=null, parse_int=null):
    return loads(fp.read(), object_hook, object_pairs_hook, parse_float, parse_int)

# Real Python's json.JSONDecodeError subclasses ValueError, and this
# overlay raises ValueError for malformed JSON (via pure_json.loads) -
# expose the standard name bound to ValueError so `except
# json.JSONDecodeError:` works (EL can't subclass the native
# ValueError type; same approach as dataclasses.FrozenInstanceError).
JSONDecodeError = ValueError

__all__ = ['dumps', 'loads', 'dump', 'load', 'JSONDecodeError']
