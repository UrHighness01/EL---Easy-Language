"""
EL codecs Standard Library Module

Thin FFI wrapper around Python's real codecs module, for encoding/
decoding registry access and common byte-order-mark constants.
"""

import codecs as _codecs_module


def encode(obj, encoding='utf-8', errors='strict'):
    return _codecs_module.encode(obj, encoding, errors)


def decode(obj, encoding='utf-8', errors='strict'):
    return _codecs_module.decode(obj, encoding, errors)


def lookup(encoding):
    return _codecs_module.lookup(encoding)


def getencoder(encoding):
    return _codecs_module.getencoder(encoding)


def getdecoder(encoding):
    return _codecs_module.getdecoder(encoding)


def getincrementalencoder(encoding):
    return _codecs_module.getincrementalencoder(encoding)


def getincrementaldecoder(encoding):
    return _codecs_module.getincrementaldecoder(encoding)


def getreader(encoding):
    return _codecs_module.getreader(encoding)


def getwriter(encoding):
    return _codecs_module.getwriter(encoding)


def register(search_function):
    return _codecs_module.register(search_function)


def register_error(name, error_handler):
    return _codecs_module.register_error(name, error_handler)


def lookup_error(name):
    return _codecs_module.lookup_error(name)


def open(filename, mode='r', encoding=None, errors='strict', buffering=-1):
    return _codecs_module.open(filename, mode, encoding, errors, buffering)


def iterencode(iterator, encoding, errors='strict'):
    return list(_codecs_module.iterencode(iterator, encoding, errors))


def iterdecode(iterator, encoding, errors='strict'):
    return list(_codecs_module.iterdecode(iterator, encoding, errors))


BOM = _codecs_module.BOM
BOM_BE = _codecs_module.BOM_BE
BOM_LE = _codecs_module.BOM_LE
BOM_UTF8 = _codecs_module.BOM_UTF8
BOM_UTF16 = _codecs_module.BOM_UTF16
BOM_UTF16_BE = _codecs_module.BOM_UTF16_BE
BOM_UTF16_LE = _codecs_module.BOM_UTF16_LE
BOM_UTF32 = _codecs_module.BOM_UTF32
BOM_UTF32_BE = _codecs_module.BOM_UTF32_BE
BOM_UTF32_LE = _codecs_module.BOM_UTF32_LE

Codec = _codecs_module.Codec
CodecInfo = _codecs_module.CodecInfo
IncrementalEncoder = _codecs_module.IncrementalEncoder
IncrementalDecoder = _codecs_module.IncrementalDecoder
StreamWriter = _codecs_module.StreamWriter
StreamReader = _codecs_module.StreamReader
StreamReaderWriter = _codecs_module.StreamReaderWriter
StreamRecoder = _codecs_module.StreamRecoder

strict_errors = _codecs_module.strict_errors
ignore_errors = _codecs_module.ignore_errors
replace_errors = _codecs_module.replace_errors
xmlcharrefreplace_errors = _codecs_module.xmlcharrefreplace_errors
backslashreplace_errors = _codecs_module.backslashreplace_errors
namereplace_errors = _codecs_module.namereplace_errors


__all__ = [
    'encode', 'decode', 'lookup', 'getencoder', 'getdecoder',
    'getincrementalencoder', 'getincrementaldecoder', 'getreader', 'getwriter',
    'register', 'register_error', 'lookup_error', 'open',
    'iterencode', 'iterdecode',
    'BOM', 'BOM_BE', 'BOM_LE', 'BOM_UTF8', 'BOM_UTF16', 'BOM_UTF16_BE', 'BOM_UTF16_LE',
    'BOM_UTF32', 'BOM_UTF32_BE', 'BOM_UTF32_LE',
    'Codec', 'CodecInfo', 'IncrementalEncoder', 'IncrementalDecoder',
    'StreamWriter', 'StreamReader', 'StreamReaderWriter', 'StreamRecoder',
    'strict_errors', 'ignore_errors', 'replace_errors',
    'xmlcharrefreplace_errors', 'backslashreplace_errors', 'namereplace_errors',
]
