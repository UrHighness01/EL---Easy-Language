# Pure EL subset of math module (Phase 2 kick-off)
# This file provides a conservative subset implemented in EL to validate the
# pure stdlib overlay mechanism. Fallback to FFI-based stdlib remains default.

# Constants
PI = 3.141592653589793
E = 2.718281828459045
TAU = 6.283185307179586

# Helpers

def _abs(x):
    if x < 0:
        return -x
    return x

# Basic integer operations (pure EL)

def gcd(a, b):
    # Euclidean algorithm
    a = int(a)
    b = int(b)
    while b != 0:
        t = b
        b = a % t
        a = t
    return _abs(a)


def lcm(a, b):
    a = int(a)
    b = int(b)
    if a == 0 or b == 0:
        return 0
    return _abs((a // gcd(a, b)) * b)


def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def isclose(a, b, rel_tol=1e-09, abs_tol=0.0):
    # Approximate PEP 485 behavior for non-NaN finite values
    diff = _abs(a - b)
    if diff <= abs_tol:
        return True
    # max(|a|, |b|) * rel_tol
    m = _abs(a)
    if _abs(b) > m:
        m = _abs(b)
    return diff <= m * rel_tol

# Simple aggregations

def fsum(iterable):
    # Kahan summation would be more accurate; simple sum here for bootstrap
    total = 0.0
    for v in iterable:
        total = total + float(v)
    return total

# Integer math extensions

def factorial(n):
    n = int(n)
    if n < 0:
        raise ValueError('factorial() not defined for negative values')
    result = 1
    i = 2
    while i <= n:
        result = result * i
        i = i + 1
    return result


def perm(n, k=None):
    n = int(n)
    if k is None:
        k = n
    else:
        k = int(k)
    if k < 0 or n < 0 or k > n:
        return 0
    # n! / (n-k)!
    result = 1
    i = 0
    while i < k:
        result = result * (n - i)
        i = i + 1
    return result


def comb(n, k):
    n = int(n)
    k = int(k)
    if k < 0 or n < 0 or k > n:
        return 0
    # symmetry optimization
    if k > n - k:
        k = n - k
    # n! / (k! * (n-k)!) computed multiplicatively to avoid big intermediates
    num = 1
    den = 1
    i = 1
    while i <= k:
        num = num * (n - (k - i))
        den = den * i
        i = i + 1
    # integer division exact for integers
    return num // den

# Expose names
__all__ = [
    'PI', 'E', 'TAU',
    'gcd', 'lcm', 'clamp', 'isclose', 'fsum',
    'factorial', 'perm', 'comb'
]
