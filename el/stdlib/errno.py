"""EL errno Standard Library Module

Thin FFI wrapper around Python's real errno module (standard symbolic
error codes, commonly checked against OSError.errno).
"""

import errno as _errno_module

errorcode = dict(_errno_module.errorcode)

__all__ = ['errorcode']

for _name in dir(_errno_module):
    if _name.isupper():
        globals()[_name] = getattr(_errno_module, _name)
        __all__.append(_name)

del _name
