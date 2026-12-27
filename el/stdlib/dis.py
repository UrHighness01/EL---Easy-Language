"""
EL dis Standard Library Module

Thin FFI wrapper around Python's real dis module (bytecode
disassembly). Every public attribute is re-exported dynamically
rather than hardcoded one-by-one, since the exact set of opcode
names/constants varies across Python 3.9-3.13 (new opcodes are added
and removed between versions) - hardcoding a name added in a later
version would break __all__'s unconditional getattr on an older one.
"""

import dis as _dis_module

for _name in dir(_dis_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_dis_module, _name)

__all__ = [_name for _name in dir(_dis_module) if not _name.startswith('_')]
