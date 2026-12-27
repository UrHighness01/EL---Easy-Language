"""
EL asyncio.subprocess Standard Library Module

Thin FFI wrapper around Python's real asyncio.subprocess (dynamic
re-export, since the exact attribute set varies across Python
versions).
"""

import asyncio.subprocess as _subprocess_module

for _name in dir(_subprocess_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_subprocess_module, _name)

__all__ = [_name for _name in dir(_subprocess_module) if not _name.startswith('_')]
