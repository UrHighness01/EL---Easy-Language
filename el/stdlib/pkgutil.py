"""
EL pkgutil Standard Library Module

Thin FFI wrapper around Python's real pkgutil module (package/module
discovery and import utilities). Every public attribute is re-exported
dynamically rather than hardcoded one-by-one, since pkgutil's exact
attribute set varies across Python 3.9-3.13 - hardcoding a name added
in a later version would break __all__'s unconditional getattr on an
older one.
"""

import pkgutil as _pkgutil_module

for _name in dir(_pkgutil_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_pkgutil_module, _name)

__all__ = [_name for _name in dir(_pkgutil_module) if not _name.startswith('_')]
