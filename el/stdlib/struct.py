"""
EL struct Standard Library Module

Thin FFI wrapper around Python's real struct module for packing/
unpacking binary data.
"""

import struct as _struct_module


def pack(fmt, *values):
    return _struct_module.pack(fmt, *values)


def unpack(fmt, buffer):
    return _struct_module.unpack(fmt, buffer)


def calcsize(fmt):
    return _struct_module.calcsize(fmt)


def pack_into(fmt, buffer, offset, *values):
    return _struct_module.pack_into(fmt, buffer, offset, *values)


def unpack_from(fmt, buffer, offset=0):
    return _struct_module.unpack_from(fmt, buffer, offset)


error = _struct_module.error


__all__ = ['pack', 'unpack', 'calcsize', 'pack_into', 'unpack_from', 'error']
