"""
EL hmac Standard Library Module

Thin FFI wrapper around Python's real hmac module for keyed-hashing
message authentication.
"""

import hmac as _hmac_module


def _unwrap_digestmod(digestmod):
    # digestmod is commonly hashlib.sha256 etc., crossing the FFI
    # boundary wrapped as a PythonFunction (EL's (interp, args) calling
    # convention) rather than a plain Python callable - real hmac
    # internals call it bare (e.g. `self.digest_cons()`), which raised
    # "missing 2 required positional arguments: 'interp' and 'args'"
    # instead of actually hashing. A callable attribute reached via a
    # PythonObject (e.g. hashlib module obtained through
    # importlib.import_module(...).sha256) wraps as PythonMethod
    # instead, with the same EL calling convention issue.
    from el.ffi import PythonFunction as _PyFunc, PythonMethod as _PyMethod
    if isinstance(digestmod, _PyFunc):
        return digestmod.py_func
    if isinstance(digestmod, _PyMethod):
        return digestmod.py_method
    return digestmod


def new(key, msg=None, digestmod=""):
    return _hmac_module.new(key, msg, _unwrap_digestmod(digestmod))


new._python_type = _hmac_module.HMAC


def compare_digest(a, b):
    return _hmac_module.compare_digest(a, b)


def digest(key, msg, digest):
    return _hmac_module.digest(key, msg, _unwrap_digestmod(digest))


__all__ = ['new', 'compare_digest', 'digest']
