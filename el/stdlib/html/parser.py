"""EL html.parser Standard Library Module - thin FFI wrapper.

A streaming HTML/XHTML parser, backed by Python's real html.parser.
"""
import html.parser as _parser_module

HTMLParser = _parser_module.HTMLParser
unescape = _parser_module.unescape

__all__ = ['HTMLParser', 'unescape']

# html5_entities was added in Python 3.13; guard both its assignment
# and its __all__ listing (load_module() getattr's every name in
# __all__ unconditionally, so a conditionally-defined name must also
# be conditionally listed).
if hasattr(_parser_module, 'html5_entities'):
    html5_entities = _parser_module.html5_entities
    __all__.append('html5_entities')
