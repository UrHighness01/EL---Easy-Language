from __future__ import annotations
r"""
EL Math Standard Library Module

Provides mathematical functions and constants.

This module wraps Python's built-in math library to expose a consistent API
to EL programs via FFI.
"""

# Import Python's math using importlib to avoid circular import
import math as _math_module
#REMOVED#('math')


# Mathematical constants
pi = _math_module.pi
e = _math_module.e
tau = _math_module.tau
inf = _math_module.inf
nan = _math_module.nan


# Trigonometric functions
def sin(x: float) -> float:
    """Return the sine of x (measured in radians)."""
    return _math_module.sin(x)


def cos(x: float) -> float:
    """Return the cosine of x (measured in radians)."""
    return _math_module.cos(x)


def tan(x: float) -> float:
    """Return the tangent of x (measured in radians)."""
    return _math_module.tan(x)


def asin(x: float) -> float:
    """Return the arc sine of x (in radians)."""
    return _math_module.asin(x)


def acos(x: float) -> float:
    """Return the arc cosine of x (in radians)."""
    return _math_module.acos(x)


def atan(x: float) -> float:
    """Return the arc tangent of x (in radians)."""
    return _math_module.atan(x)


def atan2(*args) -> float:
    """Return atan(y / x) in radians, using signs to determine quadrant."""
    interp, (y, x) = _split_interp(args)
    return _math_module.atan2(_resolve_float(interp, y), _resolve_float(interp, x))

atan2._el_raw_args = True


# Hyperbolic functions
def sinh(x: float) -> float:
    """Return the hyperbolic sine of x."""
    return _math_module.sinh(x)


def cosh(x: float) -> float:
    """Return the hyperbolic cosine of x."""
    return _math_module.cosh(x)


def tanh(x: float) -> float:
    """Return the hyperbolic tangent of x."""
    return _math_module.tanh(x)

def asinh(x: float) -> float:
    """Return the inverse hyperbolic sine of x."""
    return _math_module.asinh(x)

def acosh(x: float) -> float:
    """Return the inverse hyperbolic cosine of x."""
    return _math_module.acosh(x)

def atanh(x: float) -> float:
    """Return the inverse hyperbolic tangent of x."""
    return _math_module.atanh(x)


# Exponential and logarithmic functions
def exp(x: float) -> float:
    """Return e raised to the power x."""
    return _math_module.exp(x)


def log(*args):
    """
    Return the logarithm of x to the given base.
    If base is not specified, return the natural logarithm (base e).
    """
    interp, rest = _split_interp(args)
    x = _resolve_float(interp, rest[0])
    if len(rest) < 2 or rest[1] is None:
        return _math_module.log(x)
    return _math_module.log(x, _resolve_float(interp, rest[1]))

log._el_raw_args = True


def log10(*args) -> float:
    """Return the base-10 logarithm of x."""
    interp, (x,) = _split_interp(args)
    return _math_module.log10(_resolve_float(interp, x))

log10._el_raw_args = True


def log2(*args) -> float:
    """Return the base-2 logarithm of x."""
    interp, (x,) = _split_interp(args)
    return _math_module.log2(_resolve_float(interp, x))

log2._el_raw_args = True

def expm1(*args) -> float:
    """Return e**x - 1, accurate for small x."""
    interp, (x,) = _split_interp(args)
    return _math_module.expm1(_resolve_float(interp, x))

expm1._el_raw_args = True

def log1p(*args) -> float:
    """Return log(1 + x), accurate for small x."""
    interp, (x,) = _split_interp(args)
    return _math_module.log1p(_resolve_float(interp, x))

log1p._el_raw_args = True


# Power and root functions
def sqrt(*args) -> float:
    """Return the square root of x."""
    interp, (x,) = _split_interp(args)
    return _math_module.sqrt(_resolve_float(interp, x))

sqrt._el_raw_args = True


def pow(*args) -> float:
    """Return x raised to the power y."""
    interp, (x, y) = _split_interp(args)
    return _math_module.pow(_resolve_float(interp, x), _resolve_float(interp, y))

pow._el_raw_args = True

def cbrt(x: float) -> float:
    """Return the cube root of x."""
    # math.cbrt is available in Python 3.11+
    try:
        return _math_module.cbrt(x)  # type: ignore[attr-defined]
    except AttributeError:
        # Fallback for older versions: preserve sign
        return _math_module.copysign(abs(x) ** (1.0 / 3.0), x)


# Rounding and absolute value
# ceil/floor/trunc are tagged _el_raw_args so an EL class defining
# __ceil__/__floor__/__trunc__ is dispatched like Python's math module
# does, instead of the generic FFI boundary first flattening the
# instance into a dict (which then fails with "must be real number,
# not dict"). The wrapper still accepts plain Python calls ceil(x) --
# math.py is also imported directly as a Python module in tests.
def _make_dunder_aware(py_fn, dunder, name):
    def wrapper(*args, **kwargs):
        if len(args) == 2 and not kwargs:
            interp, x = args
        elif len(args) == 1 and list(kwargs.keys()) == ['x']:
            interp, x = args[0], kwargs['x']
        else:
            return py_fn(*args, **kwargs)
        from el.interpreter import ELInstance, _MISSING
        if isinstance(x, ELInstance):
            r = interp._try_dunder(x, dunder, [])
            if r is not _MISSING:
                return r
        return py_fn(x)
    wrapper.__name__ = name
    wrapper.__doc__ = py_fn.__doc__
    wrapper._el_raw_args = True
    return wrapper


ceil = _make_dunder_aware(_math_module.ceil, '__ceil__', 'ceil')
floor = _make_dunder_aware(_math_module.floor, '__floor__', 'floor')
trunc = _make_dunder_aware(_math_module.trunc, '__trunc__', 'trunc')


def fabs(*args) -> float:
    """Return the absolute value of x as a float."""
    interp, (x,) = _split_interp(args)
    return _math_module.fabs(_resolve_float(interp, x))

fabs._el_raw_args = True


def fmod(*args) -> float:
    """Return fmod(x, y), the remainder of x/y with the same sign as x."""
    interp, (x, y) = _split_interp(args)
    return _math_module.fmod(_resolve_float(interp, x), _resolve_float(interp, y))

fmod._el_raw_args = True


def remainder(*args) -> float:
    """Return the IEEE 754-style remainder of x with respect to y."""
    interp, (x, y) = _split_interp(args)
    return _math_module.remainder(_resolve_float(interp, x), _resolve_float(interp, y))

remainder._el_raw_args = True


# Special functions
#
# factorial/gcd/lcm/isqrt/perm/comb are tagged _el_raw_args so an EL
# class instance implementing __index__ is dispatched correctly,
# instead of the generic FFI boundary first flattening the instance
# into a dict (which then fails with "'dict' object cannot be
# interpreted as an integer") - same rationale as ceil/floor/trunc
# above.
def _split_interp(args):
    """Like _make_dunder_aware's own detection: the EL FFI calling
    convention passes the live Interpreter as args[0], while this
    module's functions are also called directly as plain Python (e.g.
    from tests) with no interp at all - distinguish by duck-typing
    (only a real Interpreter has _try_dunder)."""
    if args and hasattr(args[0], '_try_dunder'):
        return args[0], args[1:]
    return None, args


def _resolve_index(interp, x):
    from el.interpreter import ELInstance, _MISSING
    if interp is not None and isinstance(x, ELInstance):
        r = interp._try_dunder(x, '__index__', [])
        if r is not _MISSING:
            return r
    return x


def _resolve_float(interp, x):
    """Like _resolve_index, but for the float-consuming functions below
    (log/sqrt/isnan/hypot/...), which should accept an EL instance
    implementing __float__ the same way real Python's math module does."""
    from el.interpreter import ELInstance, _MISSING
    if interp is not None and isinstance(x, ELInstance):
        r = interp._try_dunder(x, '__float__', [])
        if r is not _MISSING:
            return r
    return x


def factorial(*args) -> int:
    """Return x factorial (x!)."""
    interp, (x,) = _split_interp(args)
    return _math_module.factorial(_resolve_index(interp, x))

factorial._el_raw_args = True


def gcd(*args) -> int:
    """Return the greatest common divisor of the given integers."""
    interp, rest = _split_interp(args)
    return _math_module.gcd(*[_resolve_index(interp, a) for a in rest])

gcd._el_raw_args = True


def lcm(*args) -> int:
    """Return the least common multiple of the given integers."""
    interp, rest = _split_interp(args)
    return _math_module.lcm(*[_resolve_index(interp, a) for a in rest])

lcm._el_raw_args = True

def isclose(a: float, b: float, *, rel_tol: float = 1e-09, abs_tol: float = 0.0) -> bool:
    """Return True if a is close in value to b."""
    return _math_module.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)

def isqrt(*args) -> int:
    """Return the integer square root of the non-negative integer n."""
    interp, (n,) = _split_interp(args)
    return _math_module.isqrt(_resolve_index(interp, n))

isqrt._el_raw_args = True

def prod(iterable, start: int | float = 1):
    """Return the product of a 'start' value (default: 1) and an iterable of numbers."""
    return _math_module.prod(iterable, start=start)

def perm(*args) -> int:
    """Return the number of ways to choose an ordered sequence of k elements from n items without repetition."""
    interp, rest = _split_interp(args)
    n = _resolve_index(interp, rest[0])
    k = _resolve_index(interp, rest[1]) if len(rest) > 1 and rest[1] is not None else None
    return _math_module.perm(n, k) if k is not None else _math_module.perm(n)

perm._el_raw_args = True

def comb(*args) -> int:
    """Return the number of ways to choose k items from n items without repetition and without order."""
    interp, (n, k) = _split_interp(args)
    return _math_module.comb(_resolve_index(interp, n), _resolve_index(interp, k))

comb._el_raw_args = True


# Degree/radian conversion
def degrees(*args) -> float:
    """Convert angle x from radians to degrees."""
    interp, (x,) = _split_interp(args)
    return _math_module.degrees(_resolve_float(interp, x))

degrees._el_raw_args = True


def radians(*args) -> float:
    """Convert angle x from degrees to radians."""
    interp, (x,) = _split_interp(args)
    return _math_module.radians(_resolve_float(interp, x))

radians._el_raw_args = True


# Utility functions
def isnan(*args) -> bool:
    """Return True if x is NaN (not a number)."""
    interp, (x,) = _split_interp(args)
    return _math_module.isnan(_resolve_float(interp, x))

isnan._el_raw_args = True


def isinf(*args) -> bool:
    """Return True if x is positive or negative infinity."""
    interp, (x,) = _split_interp(args)
    return _math_module.isinf(_resolve_float(interp, x))

isinf._el_raw_args = True


def isfinite(*args) -> bool:
    """Return True if x is neither infinity nor NaN."""
    interp, (x,) = _split_interp(args)
    return _math_module.isfinite(_resolve_float(interp, x))

isfinite._el_raw_args = True


def copysign(*args) -> float:
    """Return x with the sign of y."""
    interp, (x, y) = _split_interp(args)
    return _math_module.copysign(_resolve_float(interp, x), _resolve_float(interp, y))

copysign._el_raw_args = True

def hypot(*args) -> float:
    """Return the Euclidean norm, sqrt(sum(xi**2 for xi in coordinates))."""
    interp, coordinates = _split_interp(args)
    return _math_module.hypot(*[_resolve_float(interp, c) for c in coordinates])

hypot._el_raw_args = True

def dist(p: tuple | list, q: tuple | list) -> float:
    """Return the Euclidean distance between two points p and q given as iterable coordinates."""
    return _math_module.dist(p, q)

def frexp(*args) -> tuple[float, int]:
    """Return the mantissa and exponent of x."""
    interp, (x,) = _split_interp(args)
    return _math_module.frexp(_resolve_float(interp, x))

frexp._el_raw_args = True


def ldexp(*args) -> float:
    """Return x * (2**i)."""
    interp, (x, i) = _split_interp(args)
    return _math_module.ldexp(_resolve_float(interp, x), _resolve_index(interp, i))

ldexp._el_raw_args = True


def modf(*args) -> tuple[float, float]:
    """Return the fractional and integer parts of x."""
    interp, (x,) = _split_interp(args)
    return _math_module.modf(_resolve_float(interp, x))

modf._el_raw_args = True

def nextafter(x: float, y: float) -> float:
    """Return the next floating-point value after x towards y."""
    return _math_module.nextafter(x, y)

def ulp(x: float) -> float:
    """Return the value of the least significant bit of x."""
    return _math_module.ulp(x)

def erf(x: float) -> float:
    """Return the error function of x."""
    return _math_module.erf(x)

def erfc(x: float) -> float:
    """Return the complementary error function of x."""
    return _math_module.erfc(x)

def gamma(x: float) -> float:
    """Return the gamma function at x."""
    return _math_module.gamma(x)

def lgamma(x: float) -> float:
    """Return the natural logarithm of the absolute value of the gamma function at x."""
    return _math_module.lgamma(x)


def fsum(iterable):
    """Return an accurate floating point sum of values in the iterable."""
    return _math_module.fsum(iterable)


def exp2(x: float) -> float:
    """Return 2 raised to the power x."""
    # math.exp2 is available in Python 3.11+
    try:
        return _math_module.exp2(x)  # type: ignore[attr-defined]
    except AttributeError:
        return 2.0 ** x


# Module exports
__all__ = [
    # Constants
    'pi', 'e', 'tau', 'inf', 'nan',
    # Trigonometric
    'sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2',
    # Hyperbolic
    'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh',
    # Exponential/Logarithmic
    'exp', 'log', 'log10', 'log2', 'expm1', 'log1p',
    # Power/Root
    'sqrt', 'pow', 'cbrt', 'exp2',
    # Rounding
    'ceil', 'floor', 'trunc', 'fabs', 'fmod', 'remainder',
    # Special
    'factorial', 'gcd', 'lcm', 'isclose', 'isqrt', 'prod', 'perm', 'comb',
    # Conversion
    'degrees', 'radians',
    # Utility
    'isnan', 'isinf', 'isfinite', 'copysign', 'hypot', 'dist', 'frexp', 'ldexp', 'modf', 'nextafter', 'ulp', 'erf', 'erfc', 'gamma', 'lgamma', 'fsum',
]
