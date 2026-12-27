"""
EL wsgiref Standard Library Module

Thin FFI wrapper around Python's real wsgiref package. Every public
attribute is re-exported dynamically rather than hardcoded one-by-one,
since the exact attribute set varies across Python 3.9-3.13.
"""

import wsgiref as _wsgiref_module

for _name in dir(_wsgiref_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_wsgiref_module, _name)

__all__ = [_name for _name in dir(_wsgiref_module) if not _name.startswith('_')]
