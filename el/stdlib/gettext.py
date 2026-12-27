"""
EL gettext Standard Library Module

Thin FFI wrapper around Python's real gettext module (i18n message
translation/catalog lookup).
"""

import gettext as _gettext_module

NullTranslations = _gettext_module.NullTranslations
GNUTranslations = _gettext_module.GNUTranslations
Catalog = _gettext_module.Catalog


def find(domain, localedir=None, languages=None, all=False):
    return _gettext_module.find(domain, localedir, languages, all)


def translation(domain, localedir=None, languages=None, class_=None,
                 fallback=False, codeset=None):
    return _gettext_module.translation(
        domain, localedir, languages, class_, fallback)


def install(domain, localedir=None, codeset=None, names=None):
    return _gettext_module.install(domain, localedir, names=names)


def textdomain(domain=None):
    return _gettext_module.textdomain(domain)


def bindtextdomain(domain, localedir=None):
    return _gettext_module.bindtextdomain(domain, localedir)


def gettext(message):
    return _gettext_module.gettext(message)


def dgettext(domain, message):
    return _gettext_module.dgettext(domain, message)


def ngettext(singular, plural, n):
    return _gettext_module.ngettext(singular, plural, n)


def dngettext(domain, singular, plural, n):
    return _gettext_module.dngettext(domain, singular, plural, n)


def pgettext(context, message):
    return _gettext_module.pgettext(context, message)


def dpgettext(domain, context, message):
    return _gettext_module.dpgettext(domain, context, message)


def npgettext(context, singular, plural, n):
    return _gettext_module.npgettext(context, singular, plural, n)


def dnpgettext(domain, context, singular, plural, n):
    return _gettext_module.dnpgettext(domain, context, singular, plural, n)


__all__ = [
    'NullTranslations', 'GNUTranslations', 'Catalog',
    'find', 'translation', 'install', 'textdomain', 'bindtextdomain',
    'gettext', 'dgettext', 'ngettext', 'dngettext',
    'pgettext', 'dpgettext', 'npgettext', 'dnpgettext',
]
