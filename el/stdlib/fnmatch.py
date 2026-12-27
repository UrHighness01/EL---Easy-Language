"""
EL fnmatch Standard Library Module

Thin FFI wrapper around Python's real fnmatch module (Unix shell-style
wildcard matching).
"""

import fnmatch as _fnmatch_module


def fnmatch(name, pat):
    return _fnmatch_module.fnmatch(name, pat)


def fnmatchcase(name, pat):
    return _fnmatch_module.fnmatchcase(name, pat)


def filter(names, pat):
    return list(_fnmatch_module.filter(names, pat))


def translate(pat):
    return _fnmatch_module.translate(pat)


__all__ = ['fnmatch', 'fnmatchcase', 'filter', 'translate']
