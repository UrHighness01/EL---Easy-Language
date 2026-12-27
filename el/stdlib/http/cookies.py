"""EL http.cookies Standard Library Module - thin FFI wrapper.

Parsing/generating HTTP cookies, backed by Python's real http.cookies.
"""
import http.cookies as _cookies_module

SimpleCookie = _cookies_module.SimpleCookie
BaseCookie = _cookies_module.BaseCookie
Morsel = _cookies_module.Morsel
CookieError = _cookies_module.CookieError


__all__ = ['SimpleCookie', 'BaseCookie', 'Morsel', 'CookieError']
