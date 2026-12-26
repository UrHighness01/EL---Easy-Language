# Pure EL bisect - drop-in replacement for Python's bisect module.
# Array bisection algorithm (binary search for insertion points).

def bisect_left(a, x, lo=0, hi=null, key=null):
    if hi is null:
        hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        v = key(a[mid]) if key is not null else a[mid]
        if v < x:
            lo = mid + 1
        else:
            hi = mid
    return lo

def bisect_right(a, x, lo=0, hi=null, key=null):
    if hi is null:
        hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        v = key(a[mid]) if key is not null else a[mid]
        if x < v:
            hi = mid
        else:
            lo = mid + 1
    return lo

def bisect(a, x, lo=0, hi=null, key=null):
    return bisect_right(a, x, lo, hi, key)

def insort_left(a, x, lo=0, hi=null, key=null):
    # Unlike bisect_left/bisect_right (where the caller is expected to
    # already pass x in key-space), insort needs to actually insert
    # the raw item x - so it transforms x through key itself for the
    # search, then inserts the original untransformed x.
    search_val = key(x) if key is not null else x
    pos = bisect_left(a, search_val, lo, hi, key)
    a.insert(pos, x)

def insort_right(a, x, lo=0, hi=null, key=null):
    search_val = key(x) if key is not null else x
    pos = bisect_right(a, search_val, lo, hi, key)
    a.insert(pos, x)

def insort(a, x, lo=0, hi=null, key=null):
    insort_right(a, x, lo, hi, key)

__all__ = ['bisect_left', 'bisect_right', 'bisect', 'insort_left', 'insort_right', 'insort']
