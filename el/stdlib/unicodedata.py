"""unicodedata FFI wrapper for EL.

Thin wrapper around Python's real unicodedata module: its data is the
full Unicode character database (names, categories, normalization
tables, ...), which isn't practical to reimplement in pure EL, the
same reasoning that keeps re/hashlib as FFI wrappers rather than
pure_stdlib reimplementations.
"""

import unicodedata as _unicodedata


def name(chr, default=None):
    if default is not None:
        return _unicodedata.name(chr, default)
    return _unicodedata.name(chr)


def category(chr):
    return _unicodedata.category(chr)


def normalize(form, unistr):
    return _unicodedata.normalize(form, unistr)


def numeric(chr, default=None):
    if default is not None:
        return _unicodedata.numeric(chr, default)
    return _unicodedata.numeric(chr)


def decimal(chr, default=None):
    if default is not None:
        return _unicodedata.decimal(chr, default)
    return _unicodedata.decimal(chr)


def digit(chr, default=None):
    if default is not None:
        return _unicodedata.digit(chr, default)
    return _unicodedata.digit(chr)


def combining(chr):
    return _unicodedata.combining(chr)


def mirrored(chr):
    return _unicodedata.mirrored(chr)


def bidirectional(chr):
    return _unicodedata.bidirectional(chr)


def east_asian_width(chr):
    return _unicodedata.east_asian_width(chr)


def lookup(name):
    return _unicodedata.lookup(name)


def is_normalized(form, unistr):
    return _unicodedata.is_normalized(form, unistr)


def decomposition(chr):
    return _unicodedata.decomposition(chr)


unidata_version = _unicodedata.unidata_version


__all__ = [
    'name', 'category', 'normalize', 'numeric', 'decimal', 'digit',
    'combining', 'mirrored', 'bidirectional', 'east_asian_width',
    'lookup', 'is_normalized', 'decomposition', 'unidata_version',
]
