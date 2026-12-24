"""
EL Pickle Standard Library Module

Thin FFI wrapper around Python's real pickle module. Serialization
format compatibility (not a pure-EL algorithmic concern) is exactly
why this stays an FFI wrapper rather than a pure_stdlib reimplementation.
"""

import pickle as _pickle


def dumps(obj, protocol=None):
    return _pickle.dumps(obj, protocol)


def loads(data):
    return _pickle.loads(data)


def dump(obj, file, protocol=None):
    _pickle.dump(obj, file, protocol)


def load(file):
    return _pickle.load(file)


PickleError = _pickle.PickleError
PicklingError = _pickle.PicklingError
UnpicklingError = _pickle.UnpicklingError
HIGHEST_PROTOCOL = _pickle.HIGHEST_PROTOCOL
DEFAULT_PROTOCOL = _pickle.DEFAULT_PROTOCOL


__all__ = [
    'dumps', 'loads', 'dump', 'load',
    'PickleError', 'PicklingError', 'UnpicklingError',
    'HIGHEST_PROTOCOL', 'DEFAULT_PROTOCOL',
]
