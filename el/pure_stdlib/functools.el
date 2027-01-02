# Functional Programming Utilities
# Higher-order functions and function manipulation

# cached_property is a builtin (like property/staticmethod/classmethod),
# but real Python code spells it functools.cached_property - re-export
# the global under this module's own namespace so that works.
cached_property = cached_property

_REDUCE_MISSING = {}

class partial:
    # Real functools.partial exposes .func/.args/.keywords for
    # introspection - a plain closure can't offer that, so this needs to
    # be a callable class instead.
    def __init__(func, *fixed_args, **fixed_kwargs):
        self.func = func
        self.args = fixed_args
        self.keywords = fixed_kwargs

    def __call__(*args, **kwargs):
        all_args = list(self.args) + list(args)
        all_kwargs = dict(self.keywords)
        for k in kwargs:
            all_kwargs[k] = kwargs[k]
        return self.func(*all_args, **all_kwargs)

    def __repr__():
        # Matches real functools.partial's repr format:
        # functools.partial(<func>, arg1, arg2, kw=val, ...)
        parts = [repr(self.func)]
        for a in self.args:
            parts.append(repr(a))
        for k in self.keywords:
            parts.append(k + "=" + repr(self.keywords[k]))
        return "functools.partial(" + ", ".join(parts) + ")"

class partialmethod:
    # functools.partialmethod(func, *args, **kwargs) stored as a class
    # attribute (e.g. `double = functools.partialmethod(multiply, 2)`)
    # needs to act as a descriptor - accessing it through an instance
    # must bind that instance as `self` (the function's own first
    # positional arg) before applying the pre-bound args/kwargs on top,
    # which plain `partial()` above can't do since it has no concept of
    # an instance at all. ELInstance's attribute lookup already honors
    # any class-attribute value implementing __get__ as a descriptor
    # (the same generic protocol a hand-written property-like class
    # would use), so this just needs to implement that.
    def __init__(func, *fixed_args, **fixed_kwargs):
        self.func = func
        self.fixed_args = fixed_args
        self.fixed_kwargs = fixed_kwargs

    def __get__(obj, objtype=null):
        func = self.func
        fixed_args = self.fixed_args
        fixed_kwargs = self.fixed_kwargs
        def bound(*args, **kwargs):
            all_args = [obj] + list(fixed_args) + list(args)
            all_kwargs = dict(fixed_kwargs)
            for k in kwargs:
                all_kwargs[k] = kwargs[k]
            return func(*all_args, **all_kwargs)
        return bound

def reduce_list(func, iterable, initial=null):
    if len(iterable) == 0:
        if initial == null:
            return null
        return initial

    if initial == null:
        result = iterable[0]
        i = 1
    else:
        result = initial
        i = 0

    while i < len(iterable):
        result = func(result, iterable[i])
        i = i + 1

    return result

def filter_list(predicate, iterable):
    result = []
    i = 0
    while i < len(iterable):
        if predicate(iterable[i]):
            result = result + [iterable[i]]
        i = i + 1
    return result

def map_list(func, iterable):
    result = []
    i = 0
    while i < len(iterable):
        result = result + [func(iterable[i])]
        i = i + 1
    return result

def compose(func1, func2):
    def wrapper(x):
        return func1(func2(x))
    return wrapper

def curry2(func):
    def wrapper(x):
        def inner(y):
            return func(x, y)
        return inner
    return wrapper

def identity(x):
    return x

def constant(value):
    def wrapper(x):
        return value
    return wrapper

def flip(func):
    def wrapper(x, y):
        return func(y, x)
    return wrapper

def apply(func, args):
    if len(args) == 0:
        return func()
    elif len(args) == 1:
        return func(args[0])
    elif len(args) == 2:
        return func(args[0], args[1])
    elif len(args) == 3:
        return func(args[0], args[1], args[2])
    else:
        return func(*args)

def memoize_simple(cache_dict):
    return cache_dict

def _make_cache_key(args, kwargs, typed=false):
    if typed:
        args = tuple([(a, type(a)) for a in args])
        if kwargs:
            kwargs = {k: (v, type(v)) for k, v in kwargs.items()}
    if kwargs:
        return (args, tuple(sorted(kwargs.items())))
    return args

def lru_cache(maxsize=128, typed=false):
    # maxsize=None (unbounded) and the plain-decorator form
    # (@lru_cache used without parentheses) are both supported, mirroring
    # Python's functools.lru_cache.
    if callable(maxsize) and maxsize is not true and maxsize is not false:
        func = maxsize
        return lru_cache()(func)

    def decorator(func):
        cache = {}
        order = []
        hits = [0]
        misses = [0]

        def wrapper(*args, **kwargs):
            key = _make_cache_key(args, kwargs, typed)
            if key in cache:
                hits[0] += 1
                # Real lru_cache evicts the *least-recently-used* entry,
                # not the least-recently-inserted one - a cache hit must
                # move this key to the most-recently-used end of `order`
                # too, or else a key that's accessed repeatedly still
                # gets evicted first just because it was inserted first.
                order.remove(key)
                order.append(key)
                return cache[key]
            misses[0] += 1
            result = func(*args, **kwargs)
            cache[key] = result
            order.append(key)
            if maxsize is not null and len(order) > maxsize:
                oldest = order.pop(0)
                del cache[oldest]
            return result

        def cache_clear():
            cache.clear()
            order.clear()
            hits[0] = 0
            misses[0] = 0

        def cache_info():
            # Real Python's lru_cache.cache_info() returns a namedtuple
            # (reprs as "CacheInfo(hits=.., misses=.., ...)"), not a
            # plain dict - matters for anything printing/logging it.
            import collections
            CacheInfo = collections.namedtuple("CacheInfo", ["hits", "misses", "maxsize", "currsize"])
            return CacheInfo(hits[0], misses[0], maxsize, len(cache))

        wrapper.cache_clear = cache_clear
        wrapper.cache_info = cache_info
        return update_wrapper(wrapper, func)
    return decorator

def cmp_to_key(mycmp):
    class K:
        def __init__(obj):
            self.obj = obj
        def __lt__(other):
            return mycmp(self.obj, other.obj) < 0
        def __gt__(other):
            return mycmp(self.obj, other.obj) > 0
        def __eq__(other):
            return mycmp(self.obj, other.obj) == 0
        def __le__(other):
            return mycmp(self.obj, other.obj) <= 0
        def __ge__(other):
            return mycmp(self.obj, other.obj) >= 0
    return K

def cache(func):
    # Unbounded caching, like Python's functools.cache (lru_cache(maxsize=None)).
    return lru_cache(maxsize=null)(func)

def update_wrapper(wrapper, wrapped):
    # Mirrors Python's functools.update_wrapper (the common __name__/
    # __doc__ case; EL functions don't carry __module__/__dict__ the
    # way Python's do).
    wrapper.__name__ = wrapped.__name__
    wrapper.__doc__ = wrapped.__doc__
    wrapper.__wrapped__ = wrapped
    return wrapper

def wraps(wrapped):
    def decorator(wrapper):
        return update_wrapper(wrapper, wrapped)
    return decorator

def singledispatch(func):
    # A simplified functools.singledispatch: dispatches on the type of
    # the first positional argument via isinstance() against each
    # registered type, in registration order (first match wins) -
    # rather than Python's full MRO-based "most specific match", since
    # EL's isinstance()/type() don't expose enough to replicate that
    # faithfully for builtin types. Covers the common case of a handful
    # of unrelated registered types.
    registry = []

    def wrapper(*args, **kwargs):
        if len(args) > 0:
            for cls, impl in registry:
                if isinstance(args[0], cls):
                    return impl(*args, **kwargs)
        return func(*args, **kwargs)

    def register(cls, impl=null):
        # `@process.register` with no explicit type argument - `cls`
        # here is actually the decorated function itself, and the
        # dispatch type must be inferred from its first parameter's
        # own type annotation (e.g. `def _(arg: int): ...`), matching
        # real Python's own singledispatch.register().
        if impl is null and type(cls).__name__ == "Function":
            annotations = getattr(cls, "__annotations__", {})
            first_param = cls.params[0] if len(cls.params) > 0 else null
            if first_param is not null and first_param in annotations:
                registry.append((annotations[first_param], cls))
                return cls
            raise TypeError("Invalid first argument to `register()`: " + repr(cls) + ". Use either `@register(some_class)` or plain `@register` on an annotated function.")
        if impl is null:
            def decorator(f):
                registry.append((cls, f))
                return f
            return decorator
        registry.append((cls, impl))
        return impl

    wrapper.register = register
    return wrapper

def singledispatchmethod(func):
    # In real Python, @singledispatchmethod dispatches on the type of
    # the first argument *after* self, since a method's implicit self
    # isn't itself a dispatch candidate. EL methods already auto-bind
    # their receiver as an implicit local rather than an explicit
    # leading parameter, so singledispatch's own "dispatch on args[0]"
    # already does the right thing here with no changes needed.
    return singledispatch(func)

def reduce(func, iterable, initializer=_REDUCE_MISSING):
    it = iter(iterable)
    if initializer is _REDUCE_MISSING:
        try:
            accum = next(it)
        except StopIteration:
            raise TypeError("reduce() of empty iterable with no initial value")
    else:
        accum = initializer
    for item in it:
        accum = func(accum, item)
    return accum

def itemgetter(*items):
    if len(items) == 1:
        item = items[0]
        def getter(obj):
            return obj[item]
        return getter
    def getter(obj):
        return tuple([obj[item] for item in items])
    return getter

def namedtuple(typename, field_names, **kwargs):
    import collections
    return collections.namedtuple(typename, field_names, **kwargs)

def recursive_repr(fillvalue="..."):
    def decorator(user_function):
        in_progress = [false]
        def wrapper(*args, **kwargs):
            if in_progress[0]:
                return fillvalue
            in_progress[0] = true
            try:
                return user_function(*args, **kwargs)
            finally:
                in_progress[0] = false
        return update_wrapper(wrapper, user_function)
    return decorator

WRAPPER_ASSIGNMENTS = ("__module__", "__name__", "__qualname__", "__annotations__", "__doc__")
WRAPPER_UPDATES = ("__dict__",)

def get_cache_token():
    return 0

def total_ordering(cls):
    # Class decorator that fills in missing comparison dunders from
    # whichever ordering method (__lt__/__le__/__gt__/__ge__) the class
    # already defines, plus __eq__ - mirrors Python's functools.total_ordering.
    has = hasattr(cls, "__lt__") or hasattr(cls, "__le__") or hasattr(cls, "__gt__") or hasattr(cls, "__ge__")
    if not has:
        raise TypeError("must define at least one ordering operation: < > <= >=")

    if hasattr(cls, "__lt__"):
        def __gt__(other):
            return not (self < other) and self != other
        def __le__(other):
            return self < other or self == other
        def __ge__(other):
            return not (self < other)
        if not hasattr(cls, "__gt__"):
            cls.__gt__ = __gt__
        if not hasattr(cls, "__le__"):
            cls.__le__ = __le__
        if not hasattr(cls, "__ge__"):
            cls.__ge__ = __ge__
    elif hasattr(cls, "__le__"):
        def __lt__(other):
            return self <= other and self != other
        def __gt__(other):
            return not (self <= other)
        def __ge__(other):
            return not (self <= other) or self == other
        if not hasattr(cls, "__lt__"):
            cls.__lt__ = __lt__
        if not hasattr(cls, "__gt__"):
            cls.__gt__ = __gt__
        if not hasattr(cls, "__ge__"):
            cls.__ge__ = __ge__
    elif hasattr(cls, "__gt__"):
        def __lt__(other):
            return not (self > other) and self != other
        def __le__(other):
            return not (self > other)
        def __ge__(other):
            return self > other or self == other
        if not hasattr(cls, "__lt__"):
            cls.__lt__ = __lt__
        if not hasattr(cls, "__le__"):
            cls.__le__ = __le__
        if not hasattr(cls, "__ge__"):
            cls.__ge__ = __ge__
    elif hasattr(cls, "__ge__"):
        def __lt__(other):
            return not (self >= other)
        def __le__(other):
            return self >= other or self == other
        def __gt__(other):
            return self >= other and self != other
        if not hasattr(cls, "__lt__"):
            cls.__lt__ = __lt__
        if not hasattr(cls, "__le__"):
            cls.__le__ = __le__
        if not hasattr(cls, "__gt__"):
            cls.__gt__ = __gt__
    return cls
