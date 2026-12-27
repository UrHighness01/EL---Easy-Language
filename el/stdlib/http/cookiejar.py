"""EL http.cookiejar Standard Library Module - thin FFI wrapper.

Cookie storage for HTTP clients, backed by Python's real http.cookiejar.
"""
import http.cookiejar as _cookiejar_module

CookieJar = _cookiejar_module.CookieJar
FileCookieJar = _cookiejar_module.FileCookieJar
MozillaCookieJar = _cookiejar_module.MozillaCookieJar
LWPCookieJar = _cookiejar_module.LWPCookieJar
Cookie = _cookiejar_module.Cookie
CookiePolicy = _cookiejar_module.CookiePolicy
DefaultCookiePolicy = _cookiejar_module.DefaultCookiePolicy
LoadError = _cookiejar_module.LoadError


__all__ = [
    'CookieJar', 'FileCookieJar', 'MozillaCookieJar', 'LWPCookieJar',
    'Cookie', 'CookiePolicy', 'DefaultCookiePolicy', 'LoadError',
]
