"""
EL Array Standard Library Module

Thin FFI wrapper around Python's real array module (space-efficient
arrays of a single primitive numeric type).
"""

import array as _array_module


def array(typecode, initializer=None):
    """Create a new array of the given typecode ('b','i','f','d', ...)."""
    if initializer is None:
        return _array_module.array(typecode)
    return _array_module.array(typecode, initializer)


array._python_type = _array_module.array


ArrayType = _array_module.array
typecodes = _array_module.typecodes


__all__ = [
    'array',
    'ArrayType',
    'typecodes',
]
