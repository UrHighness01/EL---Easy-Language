# Pure EL bisect - drop-in replacement for Python's bisect module.
# Array bisection algorithm (binary search for insertion points).

def bisect_left(a, x, lo=0, hi=null):
    if hi is null:
        hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo

def bisect_right(a, x, lo=0, hi=null):
    if hi is null:
        hi = len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < a[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo

def bisect(a, x, lo=0, hi=null):
    return bisect_right(a, x, lo, hi)

def insort_left(a, x, lo=0, hi=null):
    pos = bisect_left(a, x, lo, hi)
    a.insert(pos, x)

def insort_right(a, x, lo=0, hi=null):
    pos = bisect_right(a, x, lo, hi)
    a.insert(pos, x)

def insort(a, x, lo=0, hi=null):
    insort_right(a, x, lo, hi)

__all__ = ['bisect_left', 'bisect_right', 'bisect', 'insort_left', 'insort_right', 'insort']
