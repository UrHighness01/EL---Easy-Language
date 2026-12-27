"""
EL asyncio.streams Standard Library Module

Thin FFI wrapper around Python's real asyncio.streams (dynamic
re-export, since the exact attribute set varies across Python
versions).
"""

import asyncio.streams as _streams_module

for _name in dir(_streams_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_streams_module, _name)

__all__ = [_name for _name in dir(_streams_module) if not _name.startswith('_')]
