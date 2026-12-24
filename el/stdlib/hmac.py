"""
EL hmac Standard Library Module

Thin FFI wrapper around Python's real hmac module for keyed-hashing
message authentication.
"""

import hmac as _hmac_module


def new(key, msg=None, digestmod=""):
    return _hmac_module.new(key, msg, digestmod)


def compare_digest(a, b):
    return _hmac_module.compare_digest(a, b)


def digest(key, msg, digest):
    return _hmac_module.digest(key, msg, digest)


__all__ = ['new', 'compare_digest', 'digest']
