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

import builtins as _builtins_module
import sys as _sys_module
import traceback as _traceback_module


def _resolve_exc_type(exc):
    # EL's type() on a real Python exception instance returns a bare
    # type-name string (e.g. "ValueError"), not the real class object -
    # an established, documented EL/FFI divergence elsewhere in this
    # codebase - so `type(e)` passed into format_exception()/
    # format_exception_only() needs resolving back to the real builtin
    # exception class, or Python's own traceback internals (stricter
    # on some versions, e.g. the exceptiongroup backport used on
    # Python <3.11) reject it outright ("issubclass() arg 1 must be a
    # class").
    if isinstance(exc, str):
        resolved = getattr(_builtins_module, exc, None)
        if isinstance(resolved, type) and issubclass(resolved, BaseException):
            return resolved
    return exc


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
    exc = _resolve_exc_type(exc)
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
    exc = _resolve_exc_type(exc)
    if value is None:
        # Python 3.10+ single-argument form: format_exception_only(exc)
        return _traceback_module.format_exception_only(exc)
    return _traceback_module.format_exception_only(exc, value)


def print_exception(exc, value=None, tb=None, limit=None, file=None, chain=True):
    exc = _resolve_exc_type(exc)
    if value is None and tb is None:
        _traceback_module.print_exception(exc, limit=limit, file=file, chain=chain)
        return
    _traceback_module.print_exception(exc, value, tb, limit=limit, file=file, chain=chain)


def extract_tb(tb, limit=None):
    return _traceback_module.extract_tb(tb, limit=limit)


def format_tb(tb, limit=None):
    return _traceback_module.format_tb(tb, limit=limit)


def print_tb(tb, limit=None, file=None):
    _traceback_module.print_tb(tb, limit=limit, file=file)


def format_list(extracted_list):
    return _traceback_module.format_list(extracted_list)


def print_list(extracted_list, file=None):
    _traceback_module.print_list(extracted_list, file=file)


def format_stack(f=None, limit=None):
    return _traceback_module.format_stack(f, limit=limit)


def print_stack(f=None, limit=None, file=None):
    _traceback_module.print_stack(f, limit=limit, file=file)


def walk_tb(tb):
    return list(_traceback_module.walk_tb(tb))


def walk_stack(f):
    return list(_traceback_module.walk_stack(f))


def clear_frames(tb):
    _traceback_module.clear_frames(tb)


def print_last(limit=None, file=None, chain=True):
    _traceback_module.print_last(limit=limit, file=file, chain=chain)


FrameSummary = _traceback_module.FrameSummary
StackSummary = _traceback_module.StackSummary
TracebackException = _traceback_module.TracebackException


__all__ = [
    'format_exc', 'print_exc', 'format_exception', 'format_exception_only',
    'print_exception', 'extract_stack', 'extract_tb', 'format_tb', 'print_tb',
    'format_list', 'print_list', 'format_stack', 'print_stack', 'walk_tb',
    'walk_stack', 'clear_frames', 'print_last', 'FrameSummary', 'StackSummary',
    'TracebackException',
]

if hasattr(_traceback_module, 'BUILTIN_EXCEPTION_LIMIT'):
    BUILTIN_EXCEPTION_LIMIT = _traceback_module.BUILTIN_EXCEPTION_LIMIT
    __all__.append('BUILTIN_EXCEPTION_LIMIT')
