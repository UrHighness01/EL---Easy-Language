"""
EL runpy Standard Library Module

Thin FFI wrapper around Python's real runpy module (locating and
running Python modules/scripts without importing them first). Every
public attribute is re-exported dynamically rather than hardcoded
one-by-one, since runpy's exact attribute set varies across Python
3.9-3.13 - hardcoding a name added in a later version would break
__all__'s unconditional getattr on an older one.
"""

import runpy as _runpy_module

for _name in dir(_runpy_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_runpy_module, _name)

__all__ = [_name for _name in dir(_runpy_module) if not _name.startswith('_')]
