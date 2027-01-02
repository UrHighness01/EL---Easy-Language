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


# Distinguish an omitted initializer= from an explicitly-passed None/null,
# which is a legitimate initial accumulator value in CPython (e.g.
# functools.reduce(f, [], None) -> None, not TypeError).
_REDUCE_MISSING = object()


def reduce(interp, function, iterable, initializer=_REDUCE_MISSING):
    """
    Apply a function of two arguments cumulatively to items of an iterable.

    Example:
        result = functools.reduce(add, [1, 2, 3, 4])  # 10
    """
    # Tagged _el_raw_args (see module docstring note on reduce below)
    # so `iterable`'s elements - and `initializer` - keep their real EL
    # identity (e.g. an ELInstance with a custom __add__) instead of
    # being flattened to a plain dict of fields by the generic FFI
    # argument conversion before this function ever runs, which broke
    # any accumulator function relying on that identity.
    it = iter(iterable)
    if initializer is _REDUCE_MISSING:
        try:
            acc = next(it)
        except StopIteration:
            raise TypeError("reduce() of empty iterable with no initial value")
    else:
        acc = initializer
    for item in it:
        if _is_el_callable(function) and interp is not None:
            acc = _el_call(interp, function, [acc, item])
        else:
            acc = function(acc, item)
    return acc


reduce._el_raw_args = True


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
        # Mirror real functools.partial's introspection attributes.
        self.args = tuple(self.frozen_args)
        self.keywords = dict(self.frozen_kwargs)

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

    def __repr__(self):
        # Matches real functools.partial's repr format:
        # functools.partial(<func>, arg1, arg2, kw=val, ...)
        parts = [repr(self.func)]
        parts.extend(repr(a) for a in self.frozen_args)
        parts.extend(f"{k}={v!r}" for k, v in self.frozen_kwargs.items())
        return f"functools.partial({', '.join(parts)})"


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


partial._python_type = _functools_module.partial


class _ELLruCacheWrapper:
    """Memoizing wrapper around an EL callable (mirrors _ELPartial's EL
    calling convention). Python's own functools.lru_cache can't be used
    directly on an EL Function - it calls the wrapped object as a plain
    Python callable (fn(*args)), not EL's (interp, args) convention.
    """

    def __init__(self, func, maxsize, typed):
        self.func = func
        self.maxsize = maxsize
        self.typed = typed
        self.cache = {}
        self.order = []
        self.hits = 0
        self.misses = 0
        self.__name__ = getattr(func, '__name__', '<lru_cache>')

    def _call_func(self, args, kwargs):
        if _is_el_callable(self.func) and _interp_ref is not None:
            if kwargs:
                self.func._pending_kw_values = dict(kwargs)
            try:
                return self.func(_interp_ref, list(args))
            except TypeError:
                return self.func(_interp_ref, list(args), dict(kwargs))
        return self.func(*args, **kwargs)

    def __call__(self, *args, **kwargs):
        key = (args, tuple(sorted(kwargs.items())))
        if self.typed:
            key += (tuple(type(a) for a in args),)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        result = self._call_func(args, kwargs)
        self.cache[key] = result
        self.order.append(key)
        if self.maxsize is not None and len(self.order) > self.maxsize:
            oldest = self.order.pop(0)
            del self.cache[oldest]
        return result

    def cache_clear(self):
        self.cache.clear()
        self.order.clear()
        self.hits = 0
        self.misses = 0

    def cache_info(self):
        # A plain dict (not Python's CacheInfo namedtuple): a real
        # namedtuple loses its field names/repr once python_to_el
        # flattens it to a plain EL list, which is worse than a dict here.
        return {"hits": self.hits, "misses": self.misses,
                "maxsize": self.maxsize, "currsize": len(self.cache)}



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
    # Support the plain-decorator form (@lru_cache with no parens/call),
    # where the function itself arrives as 'maxsize'.
    if callable(maxsize) and not isinstance(maxsize, (int, type(None))):
        func = maxsize
        return lru_cache()(func)

    def decorator(func):
        if _is_el_callable(func):
            return _ELLruCacheWrapper(func, maxsize, typed)
        return _functools_module.lru_cache(maxsize=maxsize, typed=typed)(func)
    return decorator


_WRAPPER_ASSIGNMENTS = ('__module__', '__name__', '__qualname__', '__annotations__', '__doc__')


def update_wrapper(wrapper, wrapped, assigned=_WRAPPER_ASSIGNMENTS, updated=()):
    """
    Update wrapper to look like wrapped, copying metadata attributes.

    Unlike real Python's functools.update_wrapper, this never merges
    __dict__ (the default `updated=('__dict__',)` in real Python) when
    either side is an EL-native Function/AsyncFunction/GeneratorFunction:
    for those, __dict__ literally *is* the function's identity (name,
    params, body, closure, vararg, kwvar, defaults), not incidental
    metadata - blindly merging it would silently overwrite the
    wrapper's own implementation with the wrapped function's, breaking
    the wrapper's actual behavior while still appearing to "work" in
    simple pass-through cases.
    """
    for attr in assigned:
        try:
            value = getattr(wrapped, attr)
        except AttributeError:
            pass
        else:
            setattr(wrapper, attr, value)
    if not (_is_el_callable(wrapper) or _is_el_callable(wrapped)):
        for attr in updated:
            getattr(wrapper, attr).update(getattr(wrapped, attr, {}))
    try:
        wrapper.__wrapped__ = wrapped
    except (AttributeError, TypeError):
        pass
    return wrapper


def wraps(wrapped, assigned=_WRAPPER_ASSIGNMENTS, updated=()):
    """
    Decorator factory to apply update_wrapper() to a wrapper function.

    Args:
        wrapped: Original function being wrapped
        assigned: Tuple of attributes to assign directly
        updated: Tuple of attributes to update (never __dict__ for an
            EL-native wrapper/wrapped - see update_wrapper)

    Returns:
        Decorator function

    Example:
        def my_decorator(f):
            @wraps(f)
            def wrapper(*args, **kwargs):
                return f(*args, **kwargs)
            return wrapper
    """
    return _functools_module.partial(update_wrapper, wrapped=wrapped, assigned=assigned, updated=updated)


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
    return lru_cache(maxsize=None)(user_function)


def cmp_to_key(mycmp):
    """
    Convert an old-style comparison function (returning negative/zero/
    positive) to a key function, for use with sort()/sorted()/etc.
    """
    def _compare(a, b):
        if _is_el_callable(mycmp) and _interp_ref is not None:
            return _el_call(_interp_ref, mycmp, [a, b])
        return mycmp(a, b)

    class _K:
        __slots__ = ('obj',)

        def __init__(self, obj):
            self.obj = obj

        def __lt__(self, other):
            return _compare(self.obj, other.obj) < 0

        def __gt__(self, other):
            return _compare(self.obj, other.obj) > 0

        def __eq__(self, other):
            return _compare(self.obj, other.obj) == 0

        def __le__(self, other):
            return _compare(self.obj, other.obj) <= 0

        def __ge__(self, other):
            return _compare(self.obj, other.obj) >= 0

    return _K


def cached_property(func):
    """
    functools.cached_property: like @property, but the computed value is
    cached into the instance after the first access.

    Delegates to EL's own global `cached_property` decorator (the same
    one used for a bare `@cached_property` with no import), which is
    already wired into the interpreter's attribute-access/caching
    machinery - this is just a thin alias so `functools.cached_property`
    resolves too.
    """
    if _interp_ref is not None:
        factory = _interp_ref.globals.get('cached_property')
        if factory is not None:
            return factory(_interp_ref, [func])
    raise RuntimeError("functools.cached_property requires interpreter context")


def singledispatch(func):
    """
    A simplified functools.singledispatch: dispatches on the type of the
    first positional argument via isinstance() against each registered
    type, in registration order (first match wins) - rather than
    Python's full MRO-based "most specific match" - covering the common
    case of a handful of unrelated registered types. Supports both
    `@wrapper.register(SomeType)` and the bare `@wrapper.register` form
    that infers the type from the registered function's first-parameter
    annotation, matching real Python.
    """
    registry = []

    def _invoke(fn, args, kwargs):
        if _is_el_callable(fn) and _interp_ref is not None:
            return _el_call(_interp_ref, fn, list(args))
        return fn(*args, **kwargs)

    def wrapper(*args, **kwargs):
        if args:
            for cls, impl in registry:
                if isinstance(args[0], cls):
                    return _invoke(impl, args, kwargs)
        return _invoke(func, args, kwargs)

    def register(cls, impl=None):
        if impl is not None:
            registry.append((cls, impl))
            return impl
        if isinstance(cls, type):
            def decorator(fn):
                registry.append((cls, fn))
                return fn
            return decorator
        # Bare form: `cls` is actually the function being registered -
        # infer its dispatch type from its first parameter's annotation.
        fn = cls
        annotations = getattr(fn, '__annotations__', None) or {}
        params = [k for k in annotations if k != 'return']
        if not params:
            raise TypeError("Invalid first argument to `register()`: "
                             f"{fn!r}. Use either `@register(some_class)` "
                             "or plain `@register` on an annotated function.")
        registry.append((annotations[params[0]], fn))
        return fn

    wrapper.register = register
    return wrapper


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
    # Real CPython's functools.total_ordering inspects `cls` via plain
    # Python attribute access (getattr(cls, op, None) is not
    # getattr(object, op, None)) - that's meaningless for an ELClass,
    # whose EL-level methods live in its own `.attrs` dict, not as
    # Python attributes of the ELClass dataclass itself. Calling real
    # Python's implementation on one silently produces broken ordering
    # methods instead of erroring. pure_stdlib's own total_ordering
    # (el/pure_stdlib/functools.el) already implements this correctly
    # in EL terms, so delegate to it for an ELClass input rather than
    # re-deriving the same logic in Python glue code.
    if _interp_ref is not None and type(cls).__name__ == 'ELClass':
        fn = getattr(total_ordering, '_pure_total_ordering_fn', None)
        if fn is None:
            import os
            # This module is loaded standalone (via importlib outside the
            # `el` package, see Interpreter.load_module), so relative
            # imports don't work here - import by absolute path instead.
            from el.lexer import Lexer
            from el.parser import Parser
            from el.interpreter import Env as _ELEnv
            pure_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'pure_stdlib', 'functools.el')
            with open(pure_path, encoding='utf-8') as f:
                source = f.read()
            program = Parser(Lexer(source).lex()).parse()
            mod_env = _ELEnv(parent=_interp_ref.globals)
            saved_env = _interp_ref.env
            _interp_ref.env = mod_env
            try:
                _interp_ref.exec_block(program, mod_env)
            finally:
                _interp_ref.env = saved_env
            fn = mod_env.values.get('total_ordering')
            setattr(total_ordering, '_pure_total_ordering_fn', fn)
        if fn is not None:
            return fn(_interp_ref, [cls])
    return _functools_module.total_ordering(cls)


import operator as _operator_module
itemgetter = _operator_module.itemgetter
attrgetter = _operator_module.attrgetter
methodcaller = _operator_module.methodcaller

import collections as _collections_module
namedtuple = _collections_module.namedtuple

partialmethod = _functools_module.partialmethod
singledispatchmethod = _functools_module.singledispatchmethod
recursive_repr = _functools_module.recursive_repr
get_cache_token = _functools_module.get_cache_token
WRAPPER_ASSIGNMENTS = _functools_module.WRAPPER_ASSIGNMENTS
WRAPPER_UPDATES = _functools_module.WRAPPER_UPDATES


# Module exports
__all__ = [
    'reduce',
    'partial',
    'lru_cache',
    'wraps',
    'cache',
    'cmp_to_key',
    'total_ordering',
    'cached_property',
    'singledispatch',
    'itemgetter',
    'attrgetter',
    'methodcaller',
    'namedtuple',
    'partialmethod',
    'singledispatchmethod',
    'recursive_repr',
    'get_cache_token',
    'WRAPPER_ASSIGNMENTS',
    'WRAPPER_UPDATES',
]
