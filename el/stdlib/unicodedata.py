"""unicodedata FFI wrapper for EL.

Thin wrapper around Python's real unicodedata module: its data is the
full Unicode character database (names, categories, normalization
tables, ...), which isn't practical to reimplement in pure EL, the
same reasoning that keeps re/hashlib as FFI wrappers rather than
pure_stdlib reimplementations.
"""

import unicodedata as _unicodedata


# Distinguish an omitted default= (raise on unknown char) from an
# explicitly-passed None/null, which CPython returns as the default
# value (e.g. unicodedata.name("\u0378", None) -> None, not ValueError).
_MISSING = object()


def name(chr, default=_MISSING):
    if default is _MISSING:
        return _unicodedata.name(chr)
    return _unicodedata.name(chr, default)


def category(chr):
    return _unicodedata.category(chr)


def normalize(form, unistr):
    return _unicodedata.normalize(form, unistr)


def numeric(chr, default=_MISSING):
    if default is _MISSING:
        return _unicodedata.numeric(chr)
    return _unicodedata.numeric(chr, default)


def decimal(chr, default=_MISSING):
    if default is _MISSING:
        return _unicodedata.decimal(chr)
    return _unicodedata.decimal(chr, default)


def digit(chr, default=_MISSING):
    if default is _MISSING:
        return _unicodedata.digit(chr)
    return _unicodedata.digit(chr, default)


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
