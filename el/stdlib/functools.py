"""
EL Functools Standard Library Module

Provides higher-order functions and operations on callable objects.
"""

# Import Python's functools module
import functools as _functools_module


def _is_el_callable(f):
    """Check if f is an EL-native callable (Function, BuiltinFunction, etc.)."""
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                         'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _el_call(interp, f, args):
    """Call f with EL calling convention."""
    if _is_el_callable(f):
        # EL Function.__call__(self, interp, args) — pass interp + args
        try:
            return f(interp, args)
        except TypeError:
            return f(interp, args, {})
    return f(*args)


# _interp_ref is injected by the EL module loader when available
_interp_ref = None


def reduce(function, iterable, initializer=None):
    """
    Apply a function of two arguments cumulatively to items of an iterable.

    Example:
        result = functools.reduce(add, [1, 2, 3, 4])  # 10
    """
    it = iter(iterable)
    if initializer is None:
        try:
            acc = next(it)
        except StopIteration:
            raise TypeError("reduce() of empty iterable with no initial value")
    else:
        acc = initializer
    for item in it:
        if _is_el_callable(function) and _interp_ref is not None:
            acc = _el_call(_interp_ref, function, [acc, item])
        else:
            acc = function(acc, item)
    return acc


class _ELPartial:
    """Partial application wrapper that works with EL callables.

    When python_to_el wraps this as PythonFunction, it will be called as
    a plain Python callable: _ELPartial(arg1, arg2, ...).
    """

    def __init__(self, func, frozen_args, frozen_kwargs):
        self.func = func
        self.frozen_args = list(frozen_args)
        self.frozen_kwargs = dict(frozen_kwargs)
        self.__name__ = getattr(func, '__name__', '<partial>')

    def __call__(self, *args, **kwargs):
        all_args = self.frozen_args + list(args)
        all_kwargs = {**self.frozen_kwargs, **kwargs}
        if _is_el_callable(self.func) and _interp_ref is not None:
            # EL Function uses _pending_kw_values for keyword arguments
            if all_kwargs:
                self.func._pending_kw_values = all_kwargs
            try:
                return self.func(_interp_ref, all_args)
            except TypeError:
                return self.func(_interp_ref, all_args, all_kwargs)
        return self.func(*all_args, **all_kwargs)


def partial(func, *args, **kwargs):
    """
    Return a partial that works with both Python and EL callables.

    Example:
        add5 = functools.partial(add, 5)
        result = add5(10)  # 15
    """
    if _is_el_callable(func):
        return _ELPartial(func, args, kwargs)
    return _functools_module.partial(func, *args, **kwargs)


def lru_cache(maxsize=128, typed=False):
    """
    Decorator to wrap a function with a memoizing callable that saves
    up to the maxsize most recent calls.

    Args:
        maxsize: Maximum cache size (None for unlimited)
        typed: If True, arguments of different types are cached separately

    Returns:
        Decorator function

    Example:
        @lru_cache(maxsize=None)
        def fib(n):
            if n < 2:
                return n
            return fib(n-1) + fib(n-2)
    """
    return _functools_module.lru_cache(maxsize=maxsize, typed=typed)


def wraps(wrapped, assigned=None, updated=None):
    """
    Decorator factory to apply update_wrapper() to a wrapper function.

    Args:
        wrapped: Original function being wrapped
        assigned: Tuple of attributes to assign directly
        updated: Tuple of attributes to update

    Returns:
        Decorator function

    Example:
        def my_decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                return f(*args, **kwargs)
            return wrapper
    """
    if assigned is not None and updated is not None:
        return _functools_module.wraps(wrapped, assigned=assigned, updated=updated)
    elif assigned is not None:
        return _functools_module.wraps(wrapped, assigned=assigned)
    elif updated is not None:
        return _functools_module.wraps(wrapped, updated=updated)
    return _functools_module.wraps(wrapped)


def cache(user_function):
    """
    Simple lightweight unbounded cache decorator (Python 3.9+).

    Args:
        user_function: Function to cache

    Returns:
        Cached function

    Example:
        @cache
        def factorial(n):
            return n * factorial(n-1) if n else 1
    """
    # Check if Python 3.9+ cache is available
    if hasattr(_functools_module, 'cache'):
        return _functools_module.cache(user_function)
    # Fallback to lru_cache with unlimited size
    return _functools_module.lru_cache(maxsize=None)(user_function)


def total_ordering(cls):
    """
    Class decorator that fills in missing ordering methods.

    Args:
        cls: Class to decorate

    Returns:
        Class with all comparison methods

    Example:
        @total_ordering
        class Student:
            def __eq__(self, other):
                return self.name == other.name
            def __lt__(self, other):
                return self.name < other.name
    """
    return _functools_module.total_ordering(cls)


# Module exports
__all__ = [
    'reduce',
    'partial',
    'lru_cache',
    'wraps',
    'cache',
    'total_ordering',
]
