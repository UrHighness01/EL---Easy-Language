"""
EL tokenize Standard Library Module

Thin FFI wrapper around Python's real tokenize module. The module's
own functions call `readline` with plain Python calling convention,
which an unwrapped EL Function/PythonMethod can't satisfy on its own -
`_adapt_fn` bridges that the same way el/stdlib/sched.py does for its
own callback arguments.
"""

import tokenize as _tokenize_module

TokenInfo = _tokenize_module.TokenInfo
Untokenizer = _tokenize_module.Untokenizer
TokenError = _tokenize_module.TokenError


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _adapt_fn(interp, f):
    if f is None:
        return None
    from el.ffi import PythonFunction, PythonMethod
    if isinstance(f, (PythonFunction, PythonMethod)):
        return f.py_func
    if _is_el_callable(f):
        def wrapped(*args, **kwargs):
            try:
                return f(interp, list(args), kwargs)
            except TypeError:
                return f(interp, list(args))
        return wrapped
    return f


def tokenize(interp, readline):
    return list(_tokenize_module.tokenize(_adapt_fn(interp, readline)))

tokenize._el_raw_args = True


def generate_tokens(interp, readline):
    return list(_tokenize_module.generate_tokens(_adapt_fn(interp, readline)))

generate_tokens._el_raw_args = True


def untokenize(iterable):
    return _tokenize_module.untokenize(iterable)


def detect_encoding(interp, readline):
    return _tokenize_module.detect_encoding(_adapt_fn(interp, readline))

detect_encoding._el_raw_args = True


__all__ = [
    'TokenInfo', 'Untokenizer', 'TokenError',
    'tokenize', 'generate_tokens', 'untokenize', 'detect_encoding',
]
