"""
EL urllib.error Standard Library Submodule

Thin FFI wrapper around Python's real urllib.error (URLError/
HTTPError/ContentTooShortError), for code that wants the standard
`import urllib.error` / `except urllib.error.HTTPError:` form.
"""

import urllib.error as _error_module

for _name in dir(_error_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_error_module, _name)

__all__ = [_name for _name in dir(_error_module) if not _name.startswith('_')]
