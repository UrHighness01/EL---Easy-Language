# Functional Programming Utilities
# Higher-order functions and function manipulation

def partial(func, *fixed_args):
    def wrapper(*args):
        all_args = list(fixed_args) + list(args)
        return func(*all_args)
    return wrapper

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

def update_wrapper(wrapper, wrapped):
    # Mirrors Python's functools.update_wrapper (the common __name__ case;
    # EL functions don't carry __doc__/__module__/__dict__ the way Python's do).
    wrapper.__name__ = wrapped.__name__
    wrapper.__wrapped__ = wrapped
    return wrapper

def wraps(wrapped):
    def decorator(wrapper):
        return update_wrapper(wrapper, wrapped)
    return decorator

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
