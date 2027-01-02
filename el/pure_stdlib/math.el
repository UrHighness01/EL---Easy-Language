# Pure EL subset of math module (Phase 2 kick-off)
# This file provides a conservative subset implemented in EL to validate the
# pure stdlib overlay mechanism. Fallback to FFI-based stdlib remains default.

# Constants
PI = 3.141592653589793
E = 2.718281828459045
TAU = 6.283185307179586

# Python's math module exposes these lowercase (math.pi, math.e, math.tau,
# math.inf, math.nan) - kept as the primary names so `import math` under
# pure-stdlib mode matches real Python, with the original uppercase names
# kept as aliases for any existing EL code already using them.
pi = PI
e = E
tau = TAU
inf = float("inf")
nan = float("nan")

# Helpers

def _abs(x):
    if x < 0:
        return -x
    return x


def _floor(x):
    i = int(x)
    if x >= i:
        return i
    return i - 1

# Basic integer operations (pure EL)

def _gcd2(a, b):  # Euclidean algorithm, two-argument form
    a = int(a)
    b = int(b)
    while b != 0:
        t = b
        b = a % t
        a = t
    return _abs(a)


def gcd(*args):
    if len(args) == 0:
        return 0
    result = int(args[0])
    i = 1
    while i < len(args):
        result = _gcd2(result, args[i])
        i = i + 1
    return _abs(result)


def _lcm2(a, b):
    a = int(a)
    b = int(b)
    if a == 0 or b == 0:
        return 0
    return _abs((a // _gcd2(a, b)) * b)


def lcm(*args):
    if len(args) == 0:
        return 1
    result = int(args[0])
    i = 1
    while i < len(args):
        result = _lcm2(result, args[i])
        i = i + 1
    return _abs(result)


def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def isclose(a, b, rel_tol=0.000000001, abs_tol=0.0):
    if rel_tol < 0 or abs_tol < 0:
        raise ValueError('tolerances must be non-negative')
    # CPython short-circuits on a == b, which makes isclose(inf, inf) true
    # (and isclose(-0.0, 0.0) true) instead of falling through to the
    # tolerance math below.
    if a == b:
        return true
    # Two different infinities never compare close; without this guard
    # diff = inf and max(|a|, |b|) * rel_tol = inf, so inf vs any finite
    # value (and inf vs -inf) wrongly compared <= inf and returned true.
    if isinf(a) or isinf(b):
        return false
    diff = _abs(a - b)
    if diff <= abs_tol:
        return true
    # max(|a|, |b|) * rel_tol
    m = _abs(a)
    if _abs(b) > m:
        m = _abs(b)
    return diff <= m * rel_tol

def isnan(x):
    return x != x

def isinf(x):
    return (x == inf or x == -inf) and not isnan(x)

def isfinite(x):
    return not isnan(x) and not isinf(x)

# Simple aggregations

def fsum(iterable):  # Kahan summation for improved numeric stability
    total = 0.0
    c = 0.0
    for v in iterable:
        x = float(v) - c
        t = total + x
        c = (t - total) - x
        total = t
    return total


def mean(iterable):
    total = 0.0
    count = 0
    for v in iterable:
        total = total + float(v)
        count = count + 1
    if count == 0:
        raise ValueError('mean() of empty iterable')
    return total / count


def sign(x):
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def clamp01(x):
    if x < 0:
        return 0
    if x > 1:
        return 1
    return x


def lerp(a, b, t):  # Linear interpolation without clamping
    return a + (b - a) * t


def map_range(value, in_min, in_max, out_min, out_max):
    if in_max == in_min:
        raise ValueError('map_range(): in_min and in_max must differ')
    # Normalize to 0..1 then scale to out range
    t = (value - in_min) / (in_max - in_min)
    return out_min + (out_max - out_min) * t


def ipow(base, exp):  # Integer power by squaring for exp >= 0
    b = int(base)
    e = int(exp)
    if e < 0:
        raise ValueError('ipow() exponent must be >= 0')
    result = 1
    while e > 0:
        if (e % 2) == 1:
            result = result * b
        b = b * b
        e = e // 2
    return result


def median(iterable):  # Selection sort then median
    vals = []
    for v in iterable:
        vals.append(float(v))
    n = len(vals)
    if n == 0:
        raise ValueError('median() of empty iterable')
    i = 0
    while i < n - 1:
        min_i = i
        j = i + 1
        while j < n:
            if vals[j] < vals[min_i]:
                min_i = j
            j = j + 1
        if min_i != i:
            tmp = vals[i]
            vals[i] = vals[min_i]
            vals[min_i] = tmp
        i = i + 1
    mid = n // 2
    if (n % 2) == 1:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


# Median, choosing the lower of the two middle values for even-length data
def median_low(iterable):
    vals = []
    for v in iterable:
        vals.append(float(v))
    n = len(vals)
    if n == 0:
        raise ValueError('median_low() of empty iterable')
    # selection sort
    i = 0
    while i < n - 1:
        min_i = i
        j = i + 1
        while j < n:
            if vals[j] < vals[min_i]:
                min_i = j
            j = j + 1
        if min_i != i:
            tmp = vals[i]
            vals[i] = vals[min_i]
            vals[min_i] = tmp
        i = i + 1
    mid = n // 2
    if (n % 2) == 1:
        return vals[mid]
    return vals[mid - 1]


# Median, choosing the higher of the two middle values for even-length data
def median_high(iterable):
    vals = []
    for v in iterable:
        vals.append(float(v))
    n = len(vals)
    if n == 0:
        raise ValueError('median_high() of empty iterable')
    # selection sort
    i = 0
    while i < n - 1:
        min_i = i
        j = i + 1
        while j < n:
            if vals[j] < vals[min_i]:
                min_i = j
            j = j + 1
        if min_i != i:
            tmp = vals[i]
            vals[i] = vals[min_i]
            vals[min_i] = tmp
        i = i + 1
    mid = n // 2
    if (n % 2) == 1:
        return vals[mid]
    return vals[mid]


def mode(iterable):  # First-wins deterministic mode with linear scans
    vals = []
    counts = []
    for x in iterable:
        i = 0
        found = -1
        while i < len(vals):
            if vals[i] == x:
                found = i
                break
            i = i + 1
        if found == -1:
            vals.append(x)
            counts.append(1)
        else:
            counts[found] = counts[found] + 1
    # find max count; on ties, earliest encountered wins
    max_i = 0
    j = 1
    while j < len(counts):
        if counts[j] > counts[max_i]:
            max_i = j
        j = j + 1
    return vals[max_i]


def round_even(x):  # Banker's rounding: ties (.5) go to even
    f = _floor(x)
    frac = x - f
    if frac < 0.5:
        return f
    if frac > 0.5:
        return f + 1
    # exactly .5
    if (f % 2) == 0:
        return f
    return f + 1


# One-pass for mean, then second pass for sum of squares; simple and stable
def variance(iterable, sample=false):
    vals = []
    n = 0
    total = 0.0
    for v in iterable:
        fv = float(v)
        vals.append(fv)
        total = total + fv
        n = n + 1
    if n == 0:
        raise ValueError('variance() of empty iterable')
    if sample and n < 2:
        raise ValueError('sample variance requires at least two data points')
    mu = total / n
    ss = 0.0
    i = 0
    while i < len(vals):
        d = vals[i] - mu
        ss = ss + d * d
        i = i + 1
    denom = (n - 1) if sample else n
    return ss / denom


def stdev(iterable, sample=false):
    v = variance(iterable, sample)
    # simple sqrt via Newton iterations
    if v == 0:
        return 0.0
    x = v
    i = 0
    while i < 12:  # few iterations suffice
        x = 0.5 * (x + v / x)
        i = i + 1
    return x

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


def perm(n, k=null):
    n = int(n)
    if k == null:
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


# Trigonometric functions (Taylor series approximations)

def _normalize_angle(x):
    """Normalize angle to [-PI, PI] range."""
    while x > PI:
        x = x - TAU
    while x < -PI:
        x = x + TAU
    return x


def sin(x):
    """Sine function using Taylor series."""
    if isnan(x):
        return nan
    x = _normalize_angle(x)
    # sin(x) = x - x^3/3! + x^5/5! - x^7/7! + ...
    result = 0.0
    term = x
    i = 1
    while _abs(term) > 0.00000000001:  # 1e-11 precision
        result = result + term
        term = -term * x * x / ((2 * i) * (2 * i + 1))
        i = i + 1
        if i > 50:  # safety limit
            break
    return result


def cos(x):
    """Cosine function using Taylor series."""
    if isnan(x):
        return nan
    x = _normalize_angle(x)
    # cos(x) = 1 - x^2/2! + x^4/4! - x^6/6! + ...
    result = 0.0
    term = 1.0
    i = 1
    while _abs(term) > 0.00000000001:
        result = result + term
        term = -term * x * x / ((2 * i - 1) * (2 * i))
        i = i + 1
        if i > 50:
            break
    return result


def tan(x):
    """Tangent function."""
    c = cos(x)
    if _abs(c) < 0.00000000001:
        raise ValueError('tan() undefined at this point')
    return sin(x) / c


def asin(x):
    """Arcsine using Newton-Raphson method."""
    if x < -1.0 or x > 1.0:
        raise ValueError('asin() domain error')
    if x == 1.0:
        return PI / 2
    if x == -1.0:
        return -PI / 2
    # Newton-Raphson: guess iteratively
    guess = x
    i = 0
    while i < 20:
        s = sin(guess)
        c = cos(guess)
        if _abs(c) < 0.00000000001:
            break
        guess = guess - (s - x) / c
        i = i + 1
    return guess


def acos(x):
    """Arccosine."""
    return PI / 2 - asin(x)


def atan(x):
    """Arctangent using Taylor series for small x, reduction for large x."""
    if isnan(x):
        return nan
    if x > 1.0:
        return PI / 2 - atan(1.0 / x)
    if x < -1.0:
        return -PI / 2 - atan(1.0 / x)
    # atan(x) = x - x^3/3 + x^5/5 - x^7/7 + ... for |x| <= 1
    result = 0.0
    term = x
    x_sq = x * x
    i = 1
    while _abs(term) > 0.00000000001:
        result = result + term / (2 * i - 1)
        term = -term * x_sq
        i = i + 1
        if i > 100:
            break
    return result


def atan2(y, x):
    """Two-argument arctangent."""
    if x > 0:
        return atan(y / x)
    if x < 0:
        if y >= 0:
            return atan(y / x) + PI
        return atan(y / x) - PI
    # x == 0
    if y > 0:
        return PI / 2
    if y < 0:
        return -PI / 2
    raise ValueError('atan2(0, 0) is undefined')


def degrees(x):
    """Convert radians to degrees."""
    return x * 180.0 / PI


def radians(x):
    """Convert degrees to radians."""
    return x * PI / 180.0


# Exponential and logarithmic functions

def exp(x):
    """Exponential function e^x using Taylor series."""
    if isnan(x):
        return nan
    if x == inf:
        return inf
    if x > 700:  # prevent overflow
        raise OverflowError('exp() overflow')
    if x < -700:
        return 0.0
    # exp(x) = 1 + x + x^2/2! + x^3/3! + ...
    result = 1.0
    term = 1.0
    i = 1
    while _abs(term) > 0.00000000001 and i < 100:
        term = term * x / i
        result = result + term
        i = i + 1
    return result


def log(x, base=null):
    """Natural logarithm (or log to given base) using Newton-Raphson."""
    if x <= 0:
        raise ValueError('log() domain error')
    if x == 1.0:
        return 0.0
    if isinf(x):
        # log(inf) is inf. Without this guard the Newton loop below does
        # temp = inf / E repeatedly (still inf), looping forever.
        if base is null:
            return inf
        return inf / log(base)
    if isnan(x):
        return nan
    # Newton-Raphson: solve exp(y) = x
    # y_new = y_old - (exp(y_old) - x) / exp(y_old)
    # y_new = y_old - 1 + x / exp(y_old)
    # For better convergence, use initial guess
    if x > 1.0:
        guess = 0.0
        # rough estimate
        temp = x
        while temp > E:
            temp = temp / E
            guess = guess + 1.0
    else:
        guess = 0.0
        temp = x
        while temp < 1.0:
            temp = temp * E
            guess = guess - 1.0

    i = 0
    while i < 50:
        e_guess = exp(guess)
        if e_guess == 0:
            break
        new_guess = guess + (x - e_guess) / e_guess
        if _abs(new_guess - guess) < 0.00000000001:
            break
        guess = new_guess
        i = i + 1

    if base == null:
        return guess
    return guess / log(base)


def log10(x):
    """Base-10 logarithm."""
    return log(x, 10.0)


def log2(x):
    """Base-2 logarithm."""
    return log(x, 2.0)


def sqrt(x):
    """Square root using Newton-Raphson method."""
    if isnan(x):
        return nan
    if x < 0:
        raise ValueError('sqrt() domain error')
    if isinf(x):
        return inf
    if x == 0:
        return 0.0
    # Newton-Raphson: y_new = (y_old + x/y_old) / 2. Converge until the
    # guess stops changing at all (double precision's own limit) rather
    # than a fixed absolute tolerance (1e-11) - a fixed tolerance quits
    # several ULPs short of math.sqrt()'s true nearest-representable
    # result for most inputs, e.g. sqrt(2) came out as
    # 1.4142135623746899 instead of CPython's 1.4142135623730951.
    guess = x
    i = 0
    while i < 100:
        new_guess = (guess + x / guess) / 2.0
        if new_guess == guess:
            break
        guess = new_guess
        i = i + 1
    return guess


def isqrt(n):
    """Integer square root (floor(sqrt(n))), exact for arbitrarily
    large integers unlike sqrt()'s float-based Newton-Raphson."""
    n = int(n)
    if n < 0:
        raise ValueError('isqrt() argument must be nonnegative')
    if n == 0:
        return 0
    # Integer Newton iteration seeded from the bit length, so this never
    # converts n to a float (n ** 0.5 overflowed for n > ~1e308).
    if hasattr(n, "bit_length"):
        x = 1 << ((n.bit_length() + 1) // 2)
    else:
        x = int(n ** 0.5) + 1
    while true:
        y = (x + n // x) // 2
        if y >= x:
            return x
        x = y


def hypot(*coords):
    """Euclidean norm: sqrt(sum(c**2 for c in coords))."""
    s = 0
    for c in coords:
        s = s + c * c
    return sqrt(s)


def dist(p, q):
    """Euclidean distance between two points of equal dimension."""
    s = 0
    i = 0
    while i < len(p):
        d = p[i] - q[i]
        s = s + d * d
        i = i + 1
    return sqrt(s)


def remainder(x, y):
    """IEEE 754-style remainder: x - n*y, where n is the integer
    closest to x/y (ties to even) - unlike fmod()/the '%' operator,
    the result can be negative even when x is positive."""
    n = round_even(x / y)
    return float(x - n * y)


def prod(iterable, start=1):
    """Product of all elements, like sum() but multiplying."""
    result = start
    for x in iterable:
        result = result * x
    return result


def pow(x, y):
    """Power function x^y."""
    if x == 1.0:
        return 1.0
    if y == 0:
        return 1.0
    if isnan(x) or isnan(y):
        return nan
    if x == 0:
        if y > 0:
            return 0.0
        raise ValueError('pow(0, negative) is undefined')
    if x < 0 and int(y) != y:
        raise ValueError('pow(negative, non-integer) is complex')

    # For integer exponents, use repeated multiplication for accuracy
    if int(y) == y:
        iy = int(y)
        if iy >= 0:
            return float(ipow(x, iy))
        # ipow() only handles exp >= 0, so negative integer exponents
        # (e.g. math.pow(2.0, -3.0) == 0.125) go through the reciprocal.
        return 1.0 / float(ipow(x, -iy))

    # For non-integer exponents: x^y = exp(y * log(x))
    return exp(y * log(x))


# Hyperbolic functions

def sinh(x):
    """Hyperbolic sine."""
    # sinh(x) = (e^x - e^(-x)) / 2
    return (exp(x) - exp(-x)) / 2.0


def cosh(x):
    """Hyperbolic cosine."""
    # cosh(x) = (e^x + e^(-x)) / 2
    return (exp(x) + exp(-x)) / 2.0


def tanh(x):
    """Hyperbolic tangent."""
    # For large |x|, tanh saturates at +/-1.0 in float precision, but
    # exp(x) overflows past ~709 and exp(-x) underflows, so short-circuit
    # instead of computing sinh(x) / cosh(x).
    if x > 20.0:
        return 1.0
    if x < -20.0:
        return -1.0
    # tanh(x) = sinh(x) / cosh(x)
    e_pos = exp(x)
    e_neg = exp(-x)
    return (e_pos - e_neg) / (e_pos + e_neg)


# Rounding and special functions

def ceil(x):
    """Ceiling function."""
    if hasattr(x, "__ceil__"):
        return x.__ceil__()
    i = int(x)
    if x > i:
        return i + 1
    return i


def floor(x):
    """Floor function."""
    if hasattr(x, "__floor__"):
        return x.__floor__()
    return _floor(x)


def trunc(x):
    """Truncate to integer."""
    if hasattr(x, "__trunc__"):
        return x.__trunc__()
    return int(x)


def fabs(x):
    """Absolute value (floating point)."""
    return _abs(x)


def copysign(x, y):
    """Return x with the sign of y."""
    abs_x = _abs(x)
    # `-0.0 < 0` is False, so a plain comparison misses negative zero;
    # check the sign bit via the string repr (which keeps the "-0.0"
    # sign) the way Python's own copysign does.
    if y < 0 or (y == 0 and str(y)[0] == "-"):
        return -abs_x
    return abs_x


def fmod(x, y):
    """Floating-point remainder."""
    if y == 0:
        raise ValueError('fmod() division by zero')
    return float(x - trunc(x / y) * y)


def modf(x):
    """Return fractional and integer parts of x."""
    i = trunc(x)
    return [x - i, i]


# ---- Inverse hyperbolic / precision helpers / gamma / frexp ----

def asinh(x):
    """Inverse hyperbolic sine."""
    if x < 0:
        return -log(-x + sqrt(x * x + 1))
    return log(x + sqrt(x * x + 1))


def acosh(x):
    """Inverse hyperbolic cosine (x >= 1)."""
    if x < 1:
        raise ValueError("math domain error")
    return log(x + sqrt(x * x - 1))


def atanh(x):
    """Inverse hyperbolic tangent (-1 < x < 1)."""
    if x <= -1 or x >= 1:
        raise ValueError("math domain error")
    return 0.5 * log((1 + x) / (1 - x))


def expm1(x):
    """exp(x) - 1, accurate for small |x| via a Taylor series."""
    if _abs(x) < 0.0001:
        term = x
        total = x
        i = 1
        while i < 8:
            term = term * x / (i + 1)
            total = total + term
            i = i + 1
        return total
    return exp(x) - 1.0


def log1p(x):
    """log(1 + x), accurate for small |x| via a Taylor series."""
    if _abs(x) < 0.0001:
        term = x
        total = x
        i = 2
        while i <= 8:
            term = -term * x
            total = total + term / i
            i = i + 1
        return total
    return log(1.0 + x)


def ldexp(x, i):
    """Return x * (2 ** i)."""
    return x * (2.0 ** int(i))


def frexp(x):
    """Break x into mantissa and exponent: x == m * 2**e, 0.5 <= |m| < 1."""
    if x == 0:
        return (0.0, 0)
    sign = 1
    if x < 0:
        sign = -1
        x = -x
    e = int(_floor(log2(x))) + 1
    m = sign * (x / (2.0 ** e))
    while _abs(m) >= 1:
        m = m / 2.0
        e = e + 1
    while _abs(m) < 0.5:
        m = m * 2.0
        e = e - 1
    return (m, e)


def erf(x):
    """Error function (Abramowitz & Stegun 7.1.26 approximation, ~1e-7)."""
    sign = 1
    if x < 0:
        sign = -1
        x = -x
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * exp(-x * x)
    return sign * y


def gamma(x):
    """Gamma function (Lanczos approximation, g=7)."""
    if x == 0:
        raise ValueError("math domain error")
    if x < 0.5:
        return PI / (sin(PI * x) * gamma(1.0 - x))
    x = x - 1.0
    a = 0.99999999999980993
    a = a + 676.5203681218851 / (x + 1)
    a = a + -1259.1392167224028 / (x + 2)
    a = a + 771.32342877765313 / (x + 3)
    a = a + -176.61502916214059 / (x + 4)
    a = a + 12.507343278686905 / (x + 5)
    a = a + -0.13857109526572012 / (x + 6)
    a = a + 0.0000099843695780195716 / (x + 7)
    a = a + 0.00000015056327351493116 / (x + 8)
    t = x + 7.5
    return sqrt(TAU) * (t ** (x + 0.5)) * exp(-t) * a


def lgamma(x):
    """Natural log of abs(gamma(x))."""
    if x <= 0:
        raise ValueError("math domain error")
    return log(gamma(x))


def exp2(x):
    """Return 2 raised to the power x."""
    return 2.0 ** x


def cbrt(x):
    """Return the cube root of x (preserving sign)."""
    if x == 0:
        return x * 1.0
    return copysign(_abs(x) ** (1.0 / 3.0), x)


def erfc(x):
    """Return the complementary error function at x."""
    return 1.0 - erf(x)


def ulp(x):
    """Return the value of the least significant bit of the float x."""
    if isnan(x):
        return nan
    if isinf(x):
        return inf
    ax = _abs(x)
    if ax < 2.2250738585072014e-308:  # subnormal or zero
        return 5e-324
    m, e = frexp(ax)
    return ldexp(1.0, e - 53)


def nextafter(x, y):
    """Return the next floating-point value after x towards y."""
    if x == y:
        return y
    if isnan(x) or isnan(y):
        return nan
    if x == 0:
        if y < 0:
            return -5e-324
        return 5e-324
    if isinf(x):
        # y is finite here (the x == y case is handled above)
        if x > 0:
            return 1.7976931348623157e+308
        return -1.7976931348623157e+308
    step = ulp(x)
    if y > x:
        return x + step
    return x - step

# Expose names
__all__ = ['PI', 'E', 'TAU', 'pi', 'e', 'tau', 'inf', 'nan', 'isnan', 'isinf', 'isfinite', 'gcd', 'lcm', 'clamp', 'isclose', 'fsum', 'mean', 'sign', 'clamp01', 'lerp', 'map_range', 'ipow', 'median', 'median_low', 'median_high', 'mode', 'round_even', 'variance', 'stdev', 'factorial', 'perm', 'comb', 'sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2', 'degrees', 'radians', 'exp', 'log', 'log10', 'log2', 'sqrt', 'isqrt', 'hypot', 'dist', 'remainder', 'prod', 'pow', 'sinh', 'cosh', 'tanh', 'ceil', 'floor', 'trunc', 'fabs', 'copysign', 'fmod', 'modf', 'asinh', 'acosh', 'atanh', 'expm1', 'log1p', 'ldexp', 'frexp', 'erf', 'erfc', 'gamma', 'lgamma', 'exp2', 'cbrt', 'ulp', 'nextafter']

