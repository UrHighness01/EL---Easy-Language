"""
EL selectors Standard Library Module

Thin FFI wrapper around Python's real selectors module (high-level
I/O multiplexing). No EL calling-convention adaptation is needed -
register()/select() etc. take plain fileobj/events/data arguments,
not EL callables, so direct re-export is safe.
"""

import selectors as _selectors_module

BaseSelector = _selectors_module.BaseSelector
DefaultSelector = _selectors_module.DefaultSelector
SelectSelector = _selectors_module.SelectSelector
SelectorKey = _selectors_module.SelectorKey
EVENT_READ = _selectors_module.EVENT_READ
EVENT_WRITE = _selectors_module.EVENT_WRITE

__all__ = [
    'BaseSelector', 'DefaultSelector', 'SelectSelector', 'SelectorKey',
    'EVENT_READ', 'EVENT_WRITE',
]

# PollSelector/EpollSelector/KqueueSelector/DevpollSelector are only
# defined on platforms with the matching underlying syscall (e.g. no
# EpollSelector on macOS/Windows), so guard each individually - both
# the assignment and the __all__ listing, since load_module() does an
# unconditional getattr over every name in __all__.
for _name in ('PollSelector', 'EpollSelector', 'KqueueSelector', 'DevpollSelector'):
    if hasattr(_selectors_module, _name):
        globals()[_name] = getattr(_selectors_module, _name)
        __all__.append(_name)
