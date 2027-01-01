"""EL atexit Standard Library Module

Thin FFI wrapper around Python's real atexit module. An EL callback
passed to register() can't be called bare by the real atexit machinery
(EL's Function/GeneratorFunction/... take an (interp, args) calling
convention, not a plain Python call), so it's wrapped to dispatch
through the interpreter the same way el/stdlib/functools.py does.
"""

import atexit as _atexit_module

# Injected by the EL module loader when available (same convention as
# el/stdlib/functools.py).
_interp_ref = None

# Maps id(original EL callback) to the real wrapper actually registered
# with atexit, so unregister(func) can find and remove it - real
# atexit.unregister matches by identity/equality against what was
# registered, which is never the same object as the EL callback itself.
# Keyed by id() rather than the callback itself since EL's Function
# dataclass (like most of its callable types) is unhashable by default.
_wrappers = {}


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'AsyncGeneratorFunction', 'BuiltinFunction',
                          'PythonFunction', 'PythonMethod')


def _el_call(interp, f, args):
    # Function.__call__(self, interp, args) takes no kwargs dict; some
    # other EL callables (BuiltinFunction, ...) require one - matching
    # el/stdlib/functools.py's own _el_call.
    try:
        return f(interp, args)
    except TypeError:
        return f(interp, args, {})


def register(func, *args, **kwargs):
    def _wrapped():
        if _is_el_callable(func) and _interp_ref is not None:
            return _el_call(_interp_ref, func, list(args))
        return func(*args, **kwargs)
    _wrappers[id(func)] = _wrapped
    _atexit_module.register(_wrapped)
    return func


def unregister(func):
    wrapped = _wrappers.pop(id(func), func)
    _atexit_module.unregister(wrapped)


__all__ = ['register', 'unregister']
