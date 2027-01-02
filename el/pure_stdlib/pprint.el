# Pure EL pprint - a simplified stand-in for Python's pprint module.
#
# Real pprint's layout algorithm is fairly elaborate (per-item line
# wrapping within a container, cutoffs, etc.). This covers the common
# case well: try the single-line repr first (with dict keys sorted,
# matching pprint's sort_dicts=True default); if that fits within
# `width`, use it as-is; otherwise fall back to one item per line with
# simple indentation for dict/list/tuple/set containers.

def _sorted_keys(value):
    # Real pprint tries to sort dict keys but silently falls back to
    # insertion order if the keys aren't mutually comparable (e.g. a
    # mix of str and int keys, which raises TypeError on sort()) -
    # it never lets that TypeError propagate out of pformat/pprint.
    keys = list(value.keys())
    try:
        return sorted(keys)
    except TypeError:
        return keys

def _sorted_repr(value):
    # Like repr(), but with dict keys sorted - pprint's default
    # (sort_dicts=True) differs from plain repr()'s insertion order.
    vtype = type(value)
    if vtype == "dict":
        keys = _sorted_keys(value)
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
        keys = _sorted_keys(value)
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

def isreadable(value):
    vtype = type(value)
    if vtype == "dict":
        for k in value.keys():
            if not isreadable(k) or not isreadable(value[k]):
                return false
        return true
    if vtype == "list" or vtype == "tuple" or vtype == "set" or vtype == "frozenset":
        for v in value:
            if not isreadable(v):
                return false
        return true
    return vtype == "int" or vtype == "float" or vtype == "str" or vtype == "bool" or vtype == "null" or vtype == "complex" or vtype == "bytes"

def isrecursive(value):
    return false

_module_pformat = pformat
_module_isreadable = isreadable
_module_isrecursive = isrecursive

class PrettyPrinter:
    def __init__(indent=1, width=80):
        self.indent = indent
        self.width = width

    def pformat(value):
        return _module_pformat(value, self.indent, self.width)

    def pprint(value):
        print(self.pformat(value))

    def isreadable(value):
        return _module_isreadable(value)

    def isrecursive(value):
        return _module_isrecursive(value)

def pp(value, indent=1, width=80, sort_dicts=false):
    # Python's pprint.pp() is just pprint() with sort_dicts=False by
    # default; this module's pformat() always sorts dict keys, so pp()
    # accepts (and ignores) sort_dicts for signature compatibility and
    # otherwise matches real Python's pp() output for the common case.
    print(pformat(value, indent, width))

__all__ = ['pformat', 'pprint', 'pp', 'isreadable', 'isrecursive', 'PrettyPrinter']
