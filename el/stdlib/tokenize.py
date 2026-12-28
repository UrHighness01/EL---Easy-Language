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
                          'AsyncGeneratorFunction', 'BuiltinFunction',
                          'PythonFunction', 'PythonMethod', 'ELClass')


def _adapt_fn(interp, f):
    if f is None:
        return None
    if _is_el_callable(f):
        # Route through the interpreter's unified EL-callable helper so
        # every callable kind works (including PythonMethod, which has
        # `py_method` rather than `py_func`) instead of a hand-rolled
        # try/except TypeError arity fallback.
        def wrapped(*args, **kwargs):
            return interp._invoke_el_callable_native(f, list(args), dict(kwargs))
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
