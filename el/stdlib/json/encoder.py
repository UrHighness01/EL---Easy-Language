"""EL json.encoder Standard Library Module - thin FFI wrapper.

Dynamic re-export of Python's real json.encoder module (JSONEncoder/
encode_basestring/etc.), reachable as `json.encoder` even though
`json.py` itself is a flat module, not a package.
"""
import json.encoder as _encoder_module

__all__ = []
for _name in dir(_encoder_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_encoder_module, _name)
        __all__.append(_name)
