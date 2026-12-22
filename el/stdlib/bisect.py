"""
EL Bisect Standard Library Module

Array bisection algorithm, backed by Python's bisect.
"""

import bisect as _bisect_module


def bisect_left(a, x, lo=0, hi=None):
    """Return the leftmost insertion point for x in sorted list a."""
    if hi is None:
        return _bisect_module.bisect_left(a, x, lo)
    return _bisect_module.bisect_left(a, x, lo, hi)


def bisect_right(a, x, lo=0, hi=None):
    """Return the rightmost insertion point for x in sorted list a."""
    if hi is None:
        return _bisect_module.bisect_right(a, x, lo)
    return _bisect_module.bisect_right(a, x, lo, hi)


def bisect(a, x, lo=0, hi=None):
    """Alias for bisect_right."""
    return bisect_right(a, x, lo, hi)


def insort_left(a, x, lo=0, hi=None):
    """Insert x in sorted list a, keeping it sorted (leftmost position for ties)."""
    if hi is None:
        return _bisect_module.insort_left(a, x, lo)
    return _bisect_module.insort_left(a, x, lo, hi)


def insort_right(a, x, lo=0, hi=None):
    """Insert x in sorted list a, keeping it sorted (rightmost position for ties)."""
    if hi is None:
        return _bisect_module.insort_right(a, x, lo)
    return _bisect_module.insort_right(a, x, lo, hi)


def insort(a, x, lo=0, hi=None):
    """Alias for insort_right."""
    return insort_right(a, x, lo, hi)


__all__ = [
    'bisect_left',
    'bisect_right',
    'bisect',
    'insort_left',
    'insort_right',
    'insort',
]
