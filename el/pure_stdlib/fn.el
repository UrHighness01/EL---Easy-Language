# Pure EL Functional Module
# Additional functional programming utilities beyond builtins

def constant(x):
    def _fn(*args):
        return x
    return _fn

def identity(x):
    return x

def complement(fn):
    def _not(x):
        return not fn(x)
    return _not

def thrice(fn):
    def _thrice(x):
        return fn(fn(fn(x)))
    return _thrice

def memoize(fn):
    _cache = {}
    def _memo(x):
        key = str(x)
        if key in _cache:
            return _cache[key]
        r = fn(x)
        _cache[key] = r
        return r
    return _memo

def negate(fn):
    def _neg(*args):
        return not fn(*args)
    return _neg

def spread(fn):
    # Ramda/lodash-style "spread": turns a function taking several
    # positional arguments into one taking a single list, unpacking every
    # element as a separate argument (fn(*args)) - not just the first one.
    def _spread(args):
        return fn(*args)
    return _spread

def apply_twice(fn):
    def _twice(x):
        return fn(fn(x))
    return _twice
