"""
EL wsgiref.simple_server Standard Library Module

Thin FFI wrapper around Python's real wsgiref.simple_server (a basic
WSGI HTTP server, mainly WSGIServer/WSGIRequestHandler/make_server).
Every public attribute is re-exported dynamically rather than
hardcoded one-by-one, since the exact attribute set varies across
Python 3.9-3.13.

Note: a WSGI application is a plain callable(environ, start_response)
- if an EL function/closure is passed as the application to
make_server()/WSGIServer, it crosses the FFI boundary as a generic
callable and is invoked with real Python's calling convention, not
EL's (interp, args) convention, the same documented limitation noted
for other callback-based modules (e.g. sched.py) this session. Only
the module's own names are re-exported here; making arbitrary EL
callables work as WSGI apps is out of scope for this wrapper.
"""

import wsgiref.simple_server as _simple_server_module

for _name in dir(_simple_server_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_simple_server_module, _name)

__all__ = [_name for _name in dir(_simple_server_module) if not _name.startswith('_')]
