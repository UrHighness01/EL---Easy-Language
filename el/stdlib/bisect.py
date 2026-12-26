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
    kwargs = {}
    wrapped_key = _wrap_key(key)
    if wrapped_key is not None:
        kwargs['key'] = wrapped_key
    if hi is None:
        return _bisect_module.bisect_left(a, x, lo, **kwargs)
    return _bisect_module.bisect_left(a, x, lo, hi, **kwargs)

bisect_left._el_raw_args = True


def bisect_right(interp, a, x, lo=0, hi=None, key=None):
    """Return the rightmost insertion point for x in sorted list a."""
    kwargs = {}
    wrapped_key = _wrap_key(key)
    if wrapped_key is not None:
        kwargs['key'] = wrapped_key
    if hi is None:
        return _bisect_module.bisect_right(a, x, lo, **kwargs)
    return _bisect_module.bisect_right(a, x, lo, hi, **kwargs)

bisect_right._el_raw_args = True


def bisect(interp, a, x, lo=0, hi=None, key=None):
    """Alias for bisect_right."""
    return bisect_right(interp, a, x, lo, hi, key)

bisect._el_raw_args = True


def insort_left(interp, a, x, lo=0, hi=None, key=None):
    """Insert x in sorted list a, keeping it sorted (leftmost position for ties)."""
    kwargs = {}
    wrapped_key = _wrap_key(key)
    if wrapped_key is not None:
        kwargs['key'] = wrapped_key
    if hi is None:
        return _bisect_module.insort_left(a, x, lo, **kwargs)
    return _bisect_module.insort_left(a, x, lo, hi, **kwargs)

insort_left._el_raw_args = True


def insort_right(interp, a, x, lo=0, hi=None, key=None):
    """Insert x in sorted list a, keeping it sorted (rightmost position for ties)."""
    kwargs = {}
    wrapped_key = _wrap_key(key)
    if wrapped_key is not None:
        kwargs['key'] = wrapped_key
    if hi is None:
        return _bisect_module.insort_right(a, x, lo, **kwargs)
    return _bisect_module.insort_right(a, x, lo, hi, **kwargs)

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
