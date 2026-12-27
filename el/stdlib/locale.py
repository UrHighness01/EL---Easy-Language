"""
EL locale Standard Library Module

Thin FFI wrapper around Python's real locale module, for querying and
setting the current C/POSIX locale (number/currency/date formatting,
string collation).
"""

import locale as _locale_module

LC_ALL = _locale_module.LC_ALL
LC_COLLATE = _locale_module.LC_COLLATE
LC_CTYPE = _locale_module.LC_CTYPE
LC_MONETARY = _locale_module.LC_MONETARY
LC_NUMERIC = _locale_module.LC_NUMERIC
LC_TIME = _locale_module.LC_TIME
if hasattr(_locale_module, 'LC_MESSAGES'):
    LC_MESSAGES = _locale_module.LC_MESSAGES

Error = _locale_module.Error


def setlocale(category, locale_name=None):
    return _locale_module.setlocale(category, locale_name)


def getlocale(category=_locale_module.LC_CTYPE):
    return _locale_module.getlocale(category)


def getdefaultlocale(envvars=None):
    if envvars is None:
        return _locale_module.getdefaultlocale()
    return _locale_module.getdefaultlocale(envvars)


def getpreferredencoding(do_setlocale=True):
    return _locale_module.getpreferredencoding(do_setlocale)


def localeconv():
    return _locale_module.localeconv()


def atof(string, func=float):
    return _locale_module.atof(string, func)


def atoi(string):
    return _locale_module.atoi(string)


def format_string(fmt, val, grouping=False, monetary=False):
    return _locale_module.format_string(fmt, val, grouping=grouping, monetary=monetary)


def currency(val, symbol=True, grouping=False, international=False):
    return _locale_module.currency(val, symbol=symbol, grouping=grouping, international=international)


def strcoll(string1, string2):
    return _locale_module.strcoll(string1, string2)


def strxfrm(string):
    return _locale_module.strxfrm(string)


def normalize(localename):
    return _locale_module.normalize(localename)


__all__ = [
    'LC_ALL', 'LC_COLLATE', 'LC_CTYPE', 'LC_MONETARY', 'LC_NUMERIC', 'LC_TIME',
    'Error', 'setlocale', 'getlocale', 'getdefaultlocale', 'getpreferredencoding',
    'localeconv', 'atof', 'atoi', 'format_string', 'currency', 'strcoll', 'strxfrm',
    'normalize',
]

if hasattr(_locale_module, 'LC_MESSAGES'):
    __all__.append('LC_MESSAGES')
