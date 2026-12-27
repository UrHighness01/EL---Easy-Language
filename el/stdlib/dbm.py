"""
EL dbm Standard Library Module

Thin FFI wrapper around Python's real dbm module (simple key-value
file-backed databases, delegating to whichever concrete backend -
dbm.gnu/dbm.ndbm/dbm.dumb - is available on the host). The returned
database object behaves like a dict (get/set/del/keys/close, usable as
a context manager), so no EL-level identity concerns apply here the
way they do for an ELInstance crossing the FFI boundary.
"""

import dbm as _dbm_module

error = _dbm_module.error


def open(file, flag="r", mode=0o666):
    return _dbm_module.open(file, flag, mode)


def whichdb(filename):
    return _dbm_module.whichdb(filename)


__all__ = [
    'open', 'error', 'whichdb',
]
