# Pure EL Pipe Module
# Functional pipeline / chaining utilities without Python FFI
#
# API:
#   pipe.pipe(value, *fns) -> apply functions left to right
#   pipe.compose(*fns) -> function composition (right to left)
#   pipe.curry(fn, arg) -> partially applied function
#   pipe.once(fn) -> memoized (cached) function
#   pipe.tap(fn) -> side-effect passthrough
#   pipe.flow(start, *transforms) -> sequence of transforms

def pipe(value, *fns):
    result = value
    i = 0
    while i < len(fns):
        fn = fns[i]
        result = fn(result)
        i = i + 1
    return result

def compose(*fns):
    def composed(x):
        result = x
        i = len(fns) - 1
        while i >= 0:
            result = fns[i](result)
            i = i - 1
        return result
    return composed

def curry(fn, arg):
    def curried(rest):
        return fn(arg, rest)
    return curried

def once(fn):
    _cache = {}
    def memoized(x):
        # Key the cache by the value itself, not str(x) - stringifying
        # collapsed distinct values with the same text (1 vs "1").
        if x in _cache:
            return _cache[x]
        result = fn(x)
        _cache[x] = result
        return result
    return memoized

def tap(fn):
    def tapper(x):
        fn(x)
        return x
    return tapper

def flow(start, *transforms):
    result = start
    i = 0
    while i < len(transforms):
        result = transforms[i](result)
        i = i + 1
    return result
