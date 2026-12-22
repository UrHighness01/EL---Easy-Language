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


def atan2(y: float, x: float) -> float:
    """Return atan(y / x) in radians, using signs to determine quadrant."""
    return _math_module.atan2(y, x)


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


def log(x: float, base: float | None = None) -> float:
    """
    Return the logarithm of x to the given base.
    If base is not specified, return the natural logarithm (base e).
    """
    if base is None:
        return _math_module.log(x)
    return _math_module.log(x, base)


def log10(x: float) -> float:
    """Return the base-10 logarithm of x."""
    return _math_module.log10(x)


def log2(x: float) -> float:
    """Return the base-2 logarithm of x."""
    return _math_module.log2(x)

def expm1(x: float) -> float:
    """Return e**x - 1, accurate for small x."""
    return _math_module.expm1(x)

def log1p(x: float) -> float:
    """Return log(1 + x), accurate for small x."""
    return _math_module.log1p(x)


# Power and root functions
def sqrt(x: float) -> float:
    """Return the square root of x."""
    return _math_module.sqrt(x)


def pow(x: float, y: float) -> float:
    """Return x raised to the power y."""
    return _math_module.pow(x, y)

def cbrt(x: float) -> float:
    """Return the cube root of x."""
    # math.cbrt is available in Python 3.11+
    try:
        return _math_module.cbrt(x)  # type: ignore[attr-defined]
    except AttributeError:
        # Fallback for older versions: preserve sign
        return _math_module.copysign(abs(x) ** (1.0 / 3.0), x)


# Rounding and absolute value
def ceil(x: float) -> int:
    """Return the ceiling of x as an integer (smallest integer >= x)."""
    return _math_module.ceil(x)


def floor(x: float) -> int:
    """Return the floor of x as an integer (largest integer <= x)."""
    return _math_module.floor(x)


def trunc(x: float) -> int:
    """Return x truncated to an integer (removing fractional part)."""
    return _math_module.trunc(x)


def fabs(x: float) -> float:
    """Return the absolute value of x as a float."""
    return _math_module.fabs(x)

def fmod(x: float, y: float) -> float:
    """Return fmod(x, y), the remainder of x/y with the same sign as x."""
    return _math_module.fmod(x, y)

def remainder(x: float, y: float) -> float:
    """Return the IEEE 754-style remainder of x with respect to y."""
    return _math_module.remainder(x, y)


# Special functions
def factorial(x: int) -> int:
    """Return x factorial (x!)."""
    return _math_module.factorial(x)


def gcd(*args: int) -> int:
    """Return the greatest common divisor of the given integers."""
    return _math_module.gcd(*args)


def lcm(*args: int) -> int:
    """Return the least common multiple of the given integers."""
    return _math_module.lcm(*args)

def isclose(a: float, b: float, *, rel_tol: float = 1e-09, abs_tol: float = 0.0) -> bool:
    """Return True if a is close in value to b."""
    return _math_module.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)

def isqrt(n: int) -> int:
    """Return the integer square root of the non-negative integer n."""
    return _math_module.isqrt(n)

def prod(iterable, start: int | float = 1):
    """Return the product of a 'start' value (default: 1) and an iterable of numbers."""
    return _math_module.prod(iterable, start=start)

def perm(n: int, k: int | None = None) -> int:
    """Return the number of ways to choose an ordered sequence of k elements from n items without repetition."""
    return _math_module.perm(n, k) if k is not None else _math_module.perm(n)

def comb(n: int, k: int) -> int:
    """Return the number of ways to choose k items from n items without repetition and without order."""
    return _math_module.comb(n, k)


# Degree/radian conversion
def degrees(x: float) -> float:
    """Convert angle x from radians to degrees."""
    return _math_module.degrees(x)


def radians(x: float) -> float:
    """Convert angle x from degrees to radians."""
    return _math_module.radians(x)


# Utility functions
def isnan(x: float) -> bool:
    """Return True if x is NaN (not a number)."""
    return _math_module.isnan(x)


def isinf(x: float) -> bool:
    """Return True if x is positive or negative infinity."""
    return _math_module.isinf(x)


def isfinite(x: float) -> bool:
    """Return True if x is neither infinity nor NaN."""
    return _math_module.isfinite(x)


def copysign(x: float, y: float) -> float:
    """Return x with the sign of y."""
    return _math_module.copysign(x, y)

def hypot(*coordinates: float) -> float:
    """Return the Euclidean norm, sqrt(sum(xi**2 for xi in coordinates))."""
    return _math_module.hypot(*coordinates)

def dist(p: tuple | list, q: tuple | list) -> float:
    """Return the Euclidean distance between two points p and q given as iterable coordinates."""
    return _math_module.dist(p, q)

def frexp(x: float) -> tuple[float, int]:
    """Return the mantissa and exponent of x."""
    return _math_module.frexp(x)

def ldexp(x: float, i: int) -> float:
    """Return x * (2**i)."""
    return _math_module.ldexp(x, i)

def modf(x: float) -> tuple[float, float]:
    """Return the fractional and integer parts of x."""
    return _math_module.modf(x)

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
    'sqrt', 'pow', 'cbrt',
    # Rounding
    'ceil', 'floor', 'trunc', 'fabs', 'fmod', 'remainder',
    # Special
    'factorial', 'gcd', 'lcm', 'isclose', 'isqrt', 'prod', 'perm', 'comb',
    # Conversion
    'degrees', 'radians',
    # Utility
    'isnan', 'isinf', 'isfinite', 'copysign', 'hypot', 'dist', 'frexp', 'ldexp', 'modf', 'nextafter', 'ulp', 'erf', 'erfc', 'gamma', 'lgamma',
]
