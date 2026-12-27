"""
EL asyncio.protocols Standard Library Module

Thin FFI wrapper around Python's real asyncio.protocols (dynamic
re-export, since the exact attribute set varies across Python
versions).
"""

import asyncio.protocols as _protocols_module

for _name in dir(_protocols_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_protocols_module, _name)

__all__ = [_name for _name in dir(_protocols_module) if not _name.startswith('_')]
