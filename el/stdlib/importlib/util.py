"""
EL importlib.util Standard Library Submodule

Thin FFI wrapper around Python's real importlib.util (find_spec/
module_from_spec/spec_from_file_location/etc.). Every public attribute
is re-exported dynamically since the exact set varies across
Python 3.9-3.13.
"""

import importlib.util as _util_module

for _name in dir(_util_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_util_module, _name)

__all__ = [_name for _name in dir(_util_module) if not _name.startswith('_')]
