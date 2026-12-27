"""
EL linecache Standard Library Module

Thin FFI wrapper around Python's real linecache module, for reading
lines from text files with caching.
"""

import linecache as _linecache_module

cache = _linecache_module.cache


def getline(filename, lineno, module_globals=None):
    return _linecache_module.getline(filename, lineno, module_globals)


def getlines(filename, module_globals=None):
    return _linecache_module.getlines(filename, module_globals)


def checkcache(filename=None):
    return _linecache_module.checkcache(filename)


def clearcache():
    return _linecache_module.clearcache()


def lazycache(filename, module_globals):
    return _linecache_module.lazycache(filename, module_globals)


def updatecache(filename, module_globals=None):
    return _linecache_module.updatecache(filename, module_globals)


__all__ = [
    'cache', 'getline', 'getlines', 'checkcache', 'clearcache',
    'lazycache', 'updatecache',
]
