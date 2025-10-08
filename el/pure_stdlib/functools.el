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
