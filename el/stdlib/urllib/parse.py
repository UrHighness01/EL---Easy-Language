"""
EL urllib.parse Standard Library Submodule

Thin FFI wrapper around Python's real urllib.parse, for code that wants
the standard `import urllib.parse` / `urllib.parse.urlparse(...)` form
rather than the flattened `urllib.urlparse(...)` already provided by
el/stdlib/urllib.py.
"""

import urllib.parse as _parse_module


def urlparse(url, scheme='', allow_fragments=True):
    return _parse_module.urlparse(url, scheme, allow_fragments)


def urlsplit(url, scheme='', allow_fragments=True):
    return _parse_module.urlsplit(url, scheme, allow_fragments)


def urlunparse(components):
    return _parse_module.urlunparse(tuple(components))


def urlunsplit(components):
    return _parse_module.urlunsplit(tuple(components))


def urljoin(base, url):
    return _parse_module.urljoin(base, url)


def quote(s, safe='/'):
    return _parse_module.quote(s, safe=safe)


def quote_plus(s, safe=''):
    return _parse_module.quote_plus(s, safe=safe)


def unquote(s):
    return _parse_module.unquote(s)


def unquote_plus(s):
    return _parse_module.unquote_plus(s)


def urlencode(query, doseq=False):
    return _parse_module.urlencode(query, doseq=doseq)


def parse_qs(qs, keep_blank_values=False):
    return _parse_module.parse_qs(qs, keep_blank_values=keep_blank_values)


def parse_qsl(qs, keep_blank_values=False):
    return [list(pair) for pair in _parse_module.parse_qsl(qs, keep_blank_values=keep_blank_values)]


ParseResult = _parse_module.ParseResult
SplitResult = _parse_module.SplitResult


__all__ = [
    'urlparse',
    'urlsplit',
    'urlunparse',
    'urlunsplit',
    'urljoin',
    'quote',
    'quote_plus',
    'unquote',
    'unquote_plus',
    'urlencode',
    'parse_qs',
    'parse_qsl',
    'ParseResult',
    'SplitResult',
]
