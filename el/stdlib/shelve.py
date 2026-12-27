"""
EL shelve Standard Library Module

Thin FFI wrapper around Python's real shelve module (a persistent,
dict-like object backed by a dbm database, with values pickled
transparently). The returned Shelf object behaves like a dict
(get/set/del/keys/close, usable as a context manager), so no EL-level
identity concerns apply here the way they do for an ELInstance
crossing the FFI boundary.
"""

import shelve as _shelve_module

Shelf = _shelve_module.Shelf
DbfilenameShelf = _shelve_module.DbfilenameShelf


def open(filename, flag="c", protocol=None, writeback=False):
    return _shelve_module.open(filename, flag, protocol, writeback)


__all__ = [
    'open', 'Shelf', 'DbfilenameShelf',
]
