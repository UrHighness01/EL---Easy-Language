"""
EL sqlite3 Standard Library Module

Thin FFI wrapper around Python's real sqlite3 module. connect() returns
the real Connection object, whose .cursor()/.execute()/.commit()/etc.
already work through the generic FFI PythonObject/PythonMethod wrapping
- no bespoke reimplementation needed.
"""

import sqlite3 as _sqlite3_module


def connect(database, timeout=5.0):
    return _sqlite3_module.connect(database, timeout=timeout)


Error = _sqlite3_module.Error
Warning = _sqlite3_module.Warning
IntegrityError = _sqlite3_module.IntegrityError
OperationalError = _sqlite3_module.OperationalError
ProgrammingError = _sqlite3_module.ProgrammingError
DatabaseError = _sqlite3_module.DatabaseError
Row = _sqlite3_module.Row
Connection = _sqlite3_module.Connection
Cursor = _sqlite3_module.Cursor
sqlite_version = _sqlite3_module.sqlite_version
sqlite_version_info = _sqlite3_module.sqlite_version_info


__all__ = [
    'connect',
    'Error',
    'Warning',
    'IntegrityError',
    'OperationalError',
    'ProgrammingError',
    'DatabaseError',
    'Row',
    'Connection',
    'Cursor',
    'sqlite_version',
    'sqlite_version_info',
]
