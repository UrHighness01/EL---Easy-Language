"""
EL traceback Standard Library Module

A pragmatic subset of Python's real traceback module. EL's own raised
exceptions aren't real Python exception objects with a native
traceback the way Python's are (see RuntimeErrorEL/UserExceptionEL),
so format_exc()/print_exc() report the message of whatever exception
is currently being handled (via sys.exc_info(), which EL's except
machinery still populates for real Python exceptions) rather than a
full Python-style stack trace.
"""

import sys as _sys_module
import traceback as _traceback_module


def format_exc(limit=None, chain=True):
    exc_type, exc_value, exc_tb = _sys_module.exc_info()
    if exc_value is None:
        return "NoneType: None\n"
    return _traceback_module.format_exception(exc_type, exc_value, exc_tb, limit=limit, chain=chain)[-1] \
        if exc_tb is None else "".join(_traceback_module.format_exception(exc_type, exc_value, exc_tb, limit=limit, chain=chain))


def print_exc(limit=None, file=None, chain=True):
    exc_type, exc_value, exc_tb = _sys_module.exc_info()
    if exc_value is None:
        print("NoneType: None", file=file or _sys_module.stderr)
        return
    _traceback_module.print_exception(exc_type, exc_value, exc_tb, limit=limit, file=file, chain=chain)


def format_exception(exc, value=None, tb=None, limit=None, chain=True):
    if value is None and tb is None:
        # Python 3.10+ single-argument form: format_exception(exc)
        return _traceback_module.format_exception(exc, limit=limit, chain=chain)
    return _traceback_module.format_exception(exc, value, tb, limit=limit, chain=chain)


def extract_stack(f=None, limit=None):
    return _traceback_module.extract_stack(f, limit=limit)


def format_exception_only(exc, value=None):
    # Needs no traceback object at all (just the exception type +
    # message), unlike format_exception() - useful here since EL's own
    # raised values aren't real Python exception objects with a native
    # __traceback__ the way Python's are.
    if value is None:
        # Python 3.10+ single-argument form: format_exception_only(exc)
        return _traceback_module.format_exception_only(exc)
    return _traceback_module.format_exception_only(exc, value)


def print_exception(exc, value=None, tb=None, limit=None, file=None, chain=True):
    if value is None and tb is None:
        _traceback_module.print_exception(exc, limit=limit, file=file, chain=chain)
        return
    _traceback_module.print_exception(exc, value, tb, limit=limit, file=file, chain=chain)


__all__ = ['format_exc', 'print_exc', 'format_exception', 'format_exception_only', 'print_exception', 'extract_stack']
