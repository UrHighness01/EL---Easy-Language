"""
EL importlib.metadata Standard Library Submodule

Thin FFI wrapper around Python's real importlib.metadata (version/
metadata/distributions/etc.). Every public attribute is re-exported
dynamically since the exact set varies across Python 3.9-3.13.
"""

import importlib.metadata as _metadata_module

for _name in dir(_metadata_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_metadata_module, _name)

__all__ = [_name for _name in dir(_metadata_module) if not _name.startswith('_')]
