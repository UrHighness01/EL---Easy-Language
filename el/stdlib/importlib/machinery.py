"""
EL importlib.machinery Standard Library Submodule

Thin FFI wrapper around Python's real importlib.machinery (PathFinder/
SourceFileLoader/ModuleSpec/etc.). Every public attribute is
re-exported dynamically since the exact set varies across
Python 3.9-3.13.
"""

import importlib.machinery as _machinery_module

for _name in dir(_machinery_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_machinery_module, _name)

__all__ = [_name for _name in dir(_machinery_module) if not _name.startswith('_')]
