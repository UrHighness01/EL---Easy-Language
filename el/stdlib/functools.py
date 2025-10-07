"""
EL Functools Standard Library Module

Provides higher-order functions and operations on callable objects.
"""

# Import Python's functools module
import functools as _functools_module


def reduce(function, iterable, initializer=None):
    """
    Apply a function of two arguments cumulatively to items of an iterable.

    Args:
        function: Binary function to apply
        iterable: Iterable to reduce
        initializer: Optional starting value

    Returns:
        Final reduced value

    Example:
        result = reduce(lambda x, y: x + y, [1, 2, 3, 4])  # 10
    """
    if initializer is not None:
        return _functools_module.reduce(function, iterable, initializer)
    return _functools_module.reduce(function, iterable)


def partial(func, *args, **kwargs):
    """
    Return a new partial object which when called will behave like func
    called with the positional arguments args and keyword arguments kwargs.

    Args:
        func: Function to partially apply
        *args: Positional arguments to fix
        **kwargs: Keyword arguments to fix

    Returns:
        Partial function object

    Example:
        add5 = partial(lambda x, y: x + y, 5)
        result = add5(10)  # 15
    """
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
