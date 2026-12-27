"""
EL token Standard Library Module

Thin FFI wrapper around Python's real token module (symbolic names for
the token types tokenize.py reports). Every public attribute is
re-exported dynamically rather than hardcoded one-by-one, since the
exact set of token constants (e.g. FSTRING_*/TSTRING_*) varies across
Python 3.9-3.13 - hardcoding a name added in a later version would
break __all__'s unconditional getattr on an older one.
"""

import token as _token_module

for _name in dir(_token_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_token_module, _name)

__all__ = [_name for _name in dir(_token_module) if not _name.startswith('_')]

