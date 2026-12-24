# Pure EL pprint - a simplified stand-in for Python's pprint module.
#
# Real pprint's layout algorithm is fairly elaborate (per-item line
# wrapping within a container, cutoffs, etc.). This covers the common
# case well: try the single-line repr first (with dict keys sorted,
# matching pprint's sort_dicts=True default); if that fits within
# `width`, use it as-is; otherwise fall back to one item per line with
# simple indentation for dict/list/tuple/set containers.

def _sorted_repr(value):
    # Like repr(), but with dict keys sorted - pprint's default
    # (sort_dicts=True) differs from plain repr()'s insertion order.
    vtype = type(value)
    if vtype == "dict":
        keys = sorted(list(value.keys()))
        parts = [repr(k) + ": " + _sorted_repr(value[k]) for k in keys]
        return "{" + ", ".join(parts) + "}"
    if vtype == "list":
        return "[" + ", ".join([_sorted_repr(v) for v in value]) + "]"
    if vtype == "tuple":
        if len(value) == 1:
            return "(" + _sorted_repr(value[0]) + ",)"
        return "(" + ", ".join([_sorted_repr(v) for v in value]) + ")"
    if vtype == "set" or vtype == "frozenset":
        if len(value) == 0:
            return "set()" if vtype == "set" else "frozenset()"
        return "{" + ", ".join(sorted([_sorted_repr(v) for v in value])) + "}"
    return repr(value)

def _multiline(value, indent, cur_indent):
    vtype = type(value)
    pad = " " * (cur_indent + indent)
    closing_pad = " " * cur_indent
    if vtype == "dict":
        if len(value) == 0:
            return "{}"
        keys = sorted(list(value.keys()))
        lines = [pad + repr(k) + ": " + _sorted_repr(value[k]) + "," for k in keys]
        return "{" + "\n" + "\n".join(lines) + "\n" + closing_pad + "}"
    if vtype == "list":
        if len(value) == 0:
            return "[]"
        lines = [pad + _sorted_repr(v) + "," for v in value]
        return "[" + "\n" + "\n".join(lines) + "\n" + closing_pad + "]"
    if vtype == "tuple":
        if len(value) == 0:
            return "()"
        lines = [pad + _sorted_repr(v) + "," for v in value]
        return "(" + "\n" + "\n".join(lines) + "\n" + closing_pad + ")"
    return _sorted_repr(value)

def pformat(value, indent=1, width=80):
    single_line = _sorted_repr(value)
    if len(single_line) <= width:
        return single_line
    return _multiline(value, indent, 0)

def pprint(value, indent=1, width=80):
    print(pformat(value, indent, width))

__all__ = ['pformat', 'pprint']
