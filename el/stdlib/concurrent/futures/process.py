"""
EL concurrent.futures.process Standard Library Module

Thin FFI wrapper around Python's real concurrent.futures.process
module. Dynamically re-exports every public attribute, since the
exact internal surface varies across Python versions.
"""

import concurrent.futures.process as _cf_process

__all__ = []
for _name in dir(_cf_process):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_cf_process, _name)
        __all__.append(_name)
del _name
