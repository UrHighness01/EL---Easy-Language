"""
EL Copy Standard Library Module

Shallow and deep copy operations, backed by Python's copy.
"""

import copy as _copy_module


def copy(x):
    """Return a shallow copy of x."""
    return _copy_module.copy(x)


def deepcopy(x):
    """Return a deep copy of x."""
    return _copy_module.deepcopy(x)


__all__ = [
    'copy',
    'deepcopy',
]
