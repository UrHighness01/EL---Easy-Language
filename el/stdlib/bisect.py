"""
EL Bisect Standard Library Module

Array bisection algorithm, backed by Python's bisect.

All functions are tagged _el_raw_args so EL values (lists and EL class
instances, which bridge __lt__ to Python) reach Python's bisect directly
instead of going through el_to_python's container-field conversion.
"""

import bisect as _bisect_module

# Injected by the EL module loader when available (see functools.py for
# the same pattern), needed to call an EL-native `key` callback with
# EL's (interp, args) calling convention rather than plain_fn(item).
_interp_ref = None


def _is_el_callable(f):
    return type(f).__name__ in ('Function', 'AsyncFunction', 'GeneratorFunction',
                                 'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _wrap_key(key):
    if key is None:
        return None
    if _is_el_callable(key) and _interp_ref is not None:
        return lambda item: key(_interp_ref, [item])
    return key


def bisect_left(interp, a, x, lo=0, hi=None, key=None):
    """Return the leftmost insertion point for x in sorted list a."""
    if hi is None:
        hi = len(a)
    wrapped_key = _wrap_key(key)
    if wrapped_key is None:
        return _bisect_module.bisect_left(a, x, lo, hi)
    # The real bisect module's own `key=` support needs Python 3.10+
    # (this project's CI matrix goes back to 3.9) - reimplemented here
    # by hand instead of relying on it, so this works on every
    # supported Python version.
    while lo < hi:
        mid = (lo + hi) // 2
        if wrapped_key(a[mid]) < x:
            lo = mid + 1
        else:
            hi = mid
    return lo

bisect_left._el_raw_args = True


def bisect_right(interp, a, x, lo=0, hi=None, key=None):
    """Return the rightmost insertion point for x in sorted list a."""
    if hi is None:
        hi = len(a)
    wrapped_key = _wrap_key(key)
    if wrapped_key is None:
        return _bisect_module.bisect_right(a, x, lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < wrapped_key(a[mid]):
            hi = mid
        else:
            lo = mid + 1
    return lo

bisect_right._el_raw_args = True


def bisect(interp, a, x, lo=0, hi=None, key=None):
    """Alias for bisect_right."""
    return bisect_right(interp, a, x, lo, hi, key)

bisect._el_raw_args = True


def insort_left(interp, a, x, lo=0, hi=None, key=None):
    """Insert x in sorted list a, keeping it sorted (leftmost position for ties)."""
    wrapped_key = _wrap_key(key)
    search_val = wrapped_key(x) if wrapped_key is not None else x
    pos = bisect_left(interp, a, search_val, lo, hi, key)
    a.insert(pos, x)

insort_left._el_raw_args = True


def insort_right(interp, a, x, lo=0, hi=None, key=None):
    """Insert x in sorted list a, keeping it sorted (rightmost position for ties)."""
    wrapped_key = _wrap_key(key)
    search_val = wrapped_key(x) if wrapped_key is not None else x
    pos = bisect_right(interp, a, search_val, lo, hi, key)
    a.insert(pos, x)

insort_right._el_raw_args = True


def insort(interp, a, x, lo=0, hi=None, key=None):
    """Alias for insort_right."""
    return insort_right(interp, a, x, lo, hi, key)

insort._el_raw_args = True


__all__ = [
    'bisect_left',
    'bisect_right',
    'bisect',
    'insort_left',
    'insort_right',
    'insort',
]
