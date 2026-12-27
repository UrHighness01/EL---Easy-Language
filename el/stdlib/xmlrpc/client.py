"""
EL xmlrpc.client Standard Library Module

Thin FFI wrapper around Python's real xmlrpc.client (ServerProxy,
Fault, Binary, dump/loads, etc.). Every public attribute is re-exported
dynamically rather than hardcoded one-by-one, since the exact
attribute set varies across Python 3.9-3.13.
"""

import xmlrpc.client as _client_module

for _name in dir(_client_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_client_module, _name)

__all__ = [_name for _name in dir(_client_module) if not _name.startswith('_')]
