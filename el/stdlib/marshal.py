"""
EL marshal Standard Library Module

Thin FFI wrapper around Python's real marshal module, for serializing
Python values to/from a compact binary format. Values must be of a
type marshal natively supports (ints, floats, strings, bytes, tuples,
lists, dicts, sets, bools, None, code objects) - an EL class instance
isn't one of those, so it isn't marshalable any more than it would be
in real Python.
"""

import marshal as _marshal_module


def dumps(value, version=_marshal_module.version):
    return _marshal_module.dumps(value, version)


def loads(data):
    return _marshal_module.loads(data)


def dump(value, file, version=_marshal_module.version):
    return _marshal_module.dump(value, file, version)


def load(file):
    return _marshal_module.load(file)


version = _marshal_module.version


__all__ = ['dumps', 'loads', 'dump', 'load', 'version']
