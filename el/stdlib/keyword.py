"""EL keyword Standard Library Module

Thin FFI wrapper around Python's real keyword module.
"""

import keyword as _keyword_module

kwlist = _keyword_module.kwlist
softkwlist = _keyword_module.softkwlist


def iskeyword(s):
    return _keyword_module.iskeyword(s)


def issoftkeyword(s):
    return _keyword_module.issoftkeyword(s)


__all__ = ['kwlist', 'softkwlist', 'iskeyword', 'issoftkeyword']
