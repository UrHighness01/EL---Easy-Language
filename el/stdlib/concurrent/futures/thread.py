"""
EL concurrent.futures.thread Standard Library Module

Thin FFI wrapper around Python's real concurrent.futures.thread module.
Dynamically re-exports every public attribute, since the exact
internal surface varies across Python versions.
"""

import concurrent.futures.thread as _cf_thread

__all__ = []
for _name in dir(_cf_thread):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_cf_thread, _name)
        __all__.append(_name)
del _name
