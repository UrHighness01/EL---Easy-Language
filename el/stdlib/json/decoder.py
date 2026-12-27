"""EL json.decoder Standard Library Module - thin FFI wrapper.

Dynamic re-export of Python's real json.decoder module (JSONDecoder/
JSONDecodeError/scanstring/etc.), reachable as `json.decoder` even
though `json.py` itself is a flat module, not a package.
"""
import json.decoder as _decoder_module

__all__ = []
for _name in dir(_decoder_module):
    if not _name.startswith('_'):
        globals()[_name] = getattr(_decoder_module, _name)
        __all__.append(_name)
