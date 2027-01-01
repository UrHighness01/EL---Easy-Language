"""EL select Standard Library Module

Thin FFI wrapper around Python's real select module (I/O
multiplexing - select()/poll()/epoll() over real sockets/file
descriptors, which already round-trip through FFI unchanged, e.g. from
el/stdlib/socket.py).
"""

import select as _select_module

select = _select_module.select
error = _select_module.error

__all__ = ['select', 'error']

for _name in dir(_select_module):
    if _name.isupper() or _name in ('poll', 'epoll', 'kqueue', 'devpoll'):
        if hasattr(_select_module, _name):
            globals()[_name] = getattr(_select_module, _name)
            __all__.append(_name)

del _name
