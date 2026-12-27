"""
EL filecmp Standard Library Module

Thin FFI wrapper around Python's real filecmp module, for comparing
files and directories.
"""

import filecmp as _filecmp_module

BUFSIZE = _filecmp_module.BUFSIZE
DEFAULT_IGNORES = _filecmp_module.DEFAULT_IGNORES


def cmp(f1, f2, shallow=True):
    return _filecmp_module.cmp(f1, f2, shallow)


def cmpfiles(a, b, common, shallow=True):
    return _filecmp_module.cmpfiles(a, b, common, shallow)


def clear_cache():
    return _filecmp_module.clear_cache()


dircmp = _filecmp_module.dircmp


__all__ = [
    'cmp', 'cmpfiles', 'clear_cache', 'dircmp', 'BUFSIZE', 'DEFAULT_IGNORES',
]
