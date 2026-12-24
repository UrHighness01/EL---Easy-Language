"""
EL Tarfile Standard Library Module

Thin FFI wrapper around Python's real tarfile module. TarFile.open(),
the usual entry point, is passed through directly - its .extractall()/
.getnames()/.add()/etc. already work through the generic FFI
PythonObject/PythonMethod wrapping, including use as a context manager
in a `with` block.
"""

import tarfile as _tarfile_module


def open(name=None, mode='r'):
    return _tarfile_module.open(name, mode)


TarFile = _tarfile_module.TarFile
is_tarfile = _tarfile_module.is_tarfile
TarError = _tarfile_module.TarError


__all__ = [
    'open',
    'TarFile',
    'is_tarfile',
    'TarError',
]
