"""
EL Bisect Standard Library Module

Array bisection algorithm, backed by Python's bisect.

All functions are tagged _el_raw_args so EL values (lists and EL class
instances, which bridge __lt__ to Python) reach Python's bisect directly
instead of going through el_to_python's container-field conversion.
"""

import bisect as _bisect_module


def bisect_left(interp, a, x, lo=0, hi=None):
    """Return the leftmost insertion point for x in sorted list a."""
    if hi is None:
        return _bisect_module.bisect_left(a, x, lo)
    return _bisect_module.bisect_left(a, x, lo, hi)

bisect_left._el_raw_args = True


def bisect_right(interp, a, x, lo=0, hi=None):
    """Return the rightmost insertion point for x in sorted list a."""
    if hi is None:
        return _bisect_module.bisect_right(a, x, lo)
    return _bisect_module.bisect_right(a, x, lo, hi)

bisect_right._el_raw_args = True


def bisect(interp, a, x, lo=0, hi=None):
    """Alias for bisect_right."""
    return bisect_right(interp, a, x, lo, hi)

bisect._el_raw_args = True


def insort_left(interp, a, x, lo=0, hi=None):
    """Insert x in sorted list a, keeping it sorted (leftmost position for ties)."""
    if hi is None:
        return _bisect_module.insort_left(a, x, lo)
    return _bisect_module.insort_left(a, x, lo, hi)

insort_left._el_raw_args = True


def insort_right(interp, a, x, lo=0, hi=None):
    """Insert x in sorted list a, keeping it sorted (rightmost position for ties)."""
    if hi is None:
        return _bisect_module.insort_right(a, x, lo)
    return _bisect_module.insort_right(a, x, lo, hi)

insort_right._el_raw_args = True


def insort(interp, a, x, lo=0, hi=None):
    """Alias for insort_right."""
    return insort_right(interp, a, x, lo, hi)

insort._el_raw_args = True


__all__ = [
    'bisect_left',
    'bisect_right',
    'bisect',
    'insort_left',
    'insort_right',
    'insort',
]
