"""
EL xml.sax Standard Library Module

Thin FFI wrapper around Python's real xml.sax, as its own dotted
submodule (`import xml.sax`), matching Python's real package layout.
"""

import xml.sax as _sax_module

ContentHandler = _sax_module.ContentHandler
SAXException = _sax_module.SAXException
SAXParseException = _sax_module.SAXParseException
SAXNotRecognizedException = _sax_module.SAXNotRecognizedException
SAXNotSupportedException = _sax_module.SAXNotSupportedException


def parse(source, handler, error_handler=None):
    if error_handler is None:
        return _sax_module.parse(source, handler)
    return _sax_module.parse(source, handler, error_handler)


def parseString(string, handler, error_handler=None):
    if error_handler is None:
        return _sax_module.parseString(string, handler)
    return _sax_module.parseString(string, handler, error_handler)


def make_parser(parser_list=None):
    if parser_list is None:
        return _sax_module.make_parser()
    return _sax_module.make_parser(parser_list)


__all__ = [
    'ContentHandler', 'SAXException', 'SAXParseException',
    'SAXNotRecognizedException', 'SAXNotSupportedException',
    'parse', 'parseString', 'make_parser',
]
