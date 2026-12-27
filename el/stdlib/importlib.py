"""
EL importlib Standard Library Module

Thin FFI wrapper around Python's real importlib (import_module/reload/
invalidate_caches/etc.). Every public attribute is re-exported
dynamically rather than hardcoded one-by-one, since the exact set
varies across Python 3.9-3.13.
"""

import importlib as _importlib_module

for _name in dir(_importlib_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_importlib_module, _name)

__all__ = [_name for _name in dir(_importlib_module) if not _name.startswith('_')]
