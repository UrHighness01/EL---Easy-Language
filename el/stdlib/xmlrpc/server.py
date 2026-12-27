"""
EL xmlrpc.server Standard Library Module

Thin FFI wrapper around Python's real xmlrpc.server (SimpleXMLRPCServer,
CGIXMLRPCRequestHandler, etc.). Every public attribute is re-exported
dynamically rather than hardcoded one-by-one, since the exact
attribute set varies across Python 3.9-3.13.
"""

import xmlrpc.server as _server_module

for _name in dir(_server_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_server_module, _name)

__all__ = [_name for _name in dir(_server_module) if not _name.startswith('_')]
