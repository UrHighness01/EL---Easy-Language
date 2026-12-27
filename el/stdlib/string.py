"""
EL String Standard Library Module

Common string constants and helpers, backed by Python's string module.
"""

import string as _string_module

ascii_letters = _string_module.ascii_letters
ascii_lowercase = _string_module.ascii_lowercase
ascii_uppercase = _string_module.ascii_uppercase
digits = _string_module.digits
hexdigits = _string_module.hexdigits
octdigits = _string_module.octdigits
punctuation = _string_module.punctuation
printable = _string_module.printable
whitespace = _string_module.whitespace


def capwords(s, sep=None):
    """Capitalize each word in a string split on sep (default: whitespace)."""
    return _string_module.capwords(s, sep)


Template = _string_module.Template
Formatter = _string_module.Formatter


__all__ = [
    'ascii_letters',
    'ascii_lowercase',
    'ascii_uppercase',
    'digits',
    'hexdigits',
    'octdigits',
    'punctuation',
    'printable',
    'whitespace',
    'capwords',
    'Template',
    'Formatter',
]
