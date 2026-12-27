"""
EL urllib.request Standard Library Submodule

Thin FFI wrapper around Python's real urllib.request (Request/urlopen/
build_opener/etc.), for code that wants the standard
`import urllib.request` / `urllib.request.urlopen(...)` form rather
than the flattened `urllib.get(...)` already provided by
el/stdlib/urllib.py. Every public attribute is re-exported dynamically
since the exact set varies across Python 3.9-3.13.
"""

import urllib.request as _request_module

for _name in dir(_request_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_request_module, _name)

__all__ = [_name for _name in dir(_request_module) if not _name.startswith('_')]
