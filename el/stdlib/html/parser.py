"""EL html.parser Standard Library Module - thin FFI wrapper.

A streaming HTML/XHTML parser, backed by Python's real html.parser.
"""
import html.parser as _parser_module

HTMLParser = _parser_module.HTMLParser
html5_entities = _parser_module.html5_entities
unescape = _parser_module.unescape

__all__ = ['HTMLParser', 'html5_entities', 'unescape']
