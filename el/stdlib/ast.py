"""
EL ast Standard Library Module

Thin FFI wrapper around Python's real ast module (parsing/walking
Python source into an AST, and the node classes themselves). Every
public attribute is re-exported dynamically rather than hardcoded
one-by-one, since the exact set of node classes/helpers varies across
Python 3.9-3.13 (e.g. TryStar, ParamSpec, match-statement nodes were
added in later versions) - hardcoding a name added in a later version
would break __all__'s unconditional getattr on an older one.
"""

import ast as _ast_module

for _name in dir(_ast_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_ast_module, _name)

__all__ = [_name for _name in dir(_ast_module) if not _name.startswith('_')]
