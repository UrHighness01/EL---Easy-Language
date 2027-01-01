"""EL timeit Standard Library Module

Thin FFI wrapper around Python's real timeit module. `stmt`/`setup` may
be a string (executed as Python code, exactly like real Python's own
timeit) or an EL callable - a callable is wrapped so it can actually run
through timeit's machinery, which calls it bare with zero arguments
(EL's Function/BuiltinFunction/... take an (interp, args) calling
convention instead), the same adapter el/stdlib/atexit.py uses.
"""

import timeit as _timeit_module

default_timer = _timeit_module.default_timer

# Injected by the EL module loader when available (same convention as
# el/stdlib/functools.py / el/stdlib/atexit.py).
_interp_ref = None


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'AsyncGeneratorFunction', 'BuiltinFunction',
                          'PythonFunction', 'PythonMethod')


def _adapt(stmt_or_setup):
    if _is_el_callable(stmt_or_setup):
        def _wrapped():
            try:
                return stmt_or_setup(_interp_ref, [])
            except TypeError:
                return stmt_or_setup(_interp_ref, [], {})
        return _wrapped
    return stmt_or_setup


def timeit(stmt="pass", setup="pass", number=1000000, timer=default_timer):
    return _timeit_module.timeit(_adapt(stmt), _adapt(setup), timer, number)


def repeat(stmt="pass", setup="pass", repeat=5, number=1000000, timer=default_timer):
    return _timeit_module.repeat(_adapt(stmt), _adapt(setup), timer, repeat, number)


__all__ = ['timeit', 'repeat', 'default_timer']
