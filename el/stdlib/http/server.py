"""EL http.server Standard Library Module - thin FFI wrapper.

HTTP server classes, backed by Python's real http.server. Dynamic
re-export (iterating the real module's own public names at runtime)
so the exact class set stays correct across Python 3.9-3.13 without
hardcoding any version-dependent attribute.
"""
import http.server as _server_module

__all__ = []
for _name in dir(_server_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_server_module, _name)
        __all__.append(_name)
del _name
