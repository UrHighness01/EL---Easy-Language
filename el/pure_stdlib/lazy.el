# Pure EL Lazy Module - lazy evaluation utilities

def lazy(fn):
    st = {}
    st["evaluated"] = false
    st["value"] = null
    def _lazy():
        if not st["evaluated"]:
            st["value"] = fn()
            st["evaluated"] = true
        return st["value"]
    return _lazy

def force(lazy_val):
    return lazy_val()

def memorize(fn):
    _cache = {}
    def _mem(x):
        if x in _cache:
            return _cache[x]
        r = fn(x)
        _cache[x] = r
        return r
    return _mem

def iterate(fn, seed, count):
    result = [seed]
    val = seed
    i = 0
    while i < int(count) - 1:
        val = fn(val)
        result = append(result, val)
        i = i + 1
    return result

def until(fn, initial, max_steps=1000):
    val = initial
    i = 0
    while i < int(max_steps):
        result = fn(val)
        if result == val:
            return result
        val = result
        i = i + 1
    return val
