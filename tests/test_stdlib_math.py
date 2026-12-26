r"""
Tests for el/stdlib/math.py - Math Module

These tests validate that the EL math wrappers behave like Python's math
counterparts for common cases and edge cases. We use a mix of exact comparisons
and isclose for floating-point results.
"""

import math as _math
import sys
import os

# Add el directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'el'))

from stdlib import math  # type: ignore[reportMissingImports]


def test_constants_basic():
    assert math.pi == _math.pi
    assert math.e == _math.e
    assert math.tau == _math.tau
    assert math.isinf(math.inf)
    assert math.isnan(math.nan)


def test_trigonometric():
    assert math.sin(0.0) == 0.0
    assert math.cos(0.0) == 1.0
    assert math.tan(0.0) == 0.0
    assert math.isclose(math.asin(1.0), _math.pi/2)
    assert math.isclose(math.acos(1.0), 0.0)
    assert math.isclose(math.atan(1.0), _math.pi/4)
    assert math.atan2(0.0, -1.0) == _math.atan2(0.0, -1.0)


def test_hyperbolic_and_inverse():
    x = 1.23
    assert math.sinh(x) == _math.sinh(x)
    assert math.cosh(x) == _math.cosh(x)
    assert math.tanh(x) == _math.tanh(x)
    assert math.asinh(x) == _math.asinh(x)
    assert math.acosh(2.0) == _math.acosh(2.0)
    assert math.atanh(0.5) == _math.atanh(0.5)


def test_logs_and_exp():
    x = 10.0
    assert math.exp(1.0) == _math.exp(1.0)
    assert math.log(x) == _math.log(x)
    assert math.log(x, 10) == _math.log(x, 10)
    assert math.log10(x) == _math.log10(x)
    assert math.log2(x) == _math.log2(x)
    assert math.expm1(0.001) == _math.expm1(0.001)
    assert math.log1p(0.001) == _math.log1p(0.001)


def test_power_and_roots():
    assert math.sqrt(16.0) == 4.0
    assert math.pow(2.0, 3.0) == 8.0
    assert math.isclose(math.cbrt(27.0), 3.0)


def test_rounding_and_mod():
    assert math.ceil(1.2) == 2
    assert math.floor(1.8) == 1
    assert math.trunc(1.8) == 1
    assert math.fabs(-3.5) == 3.5
    assert math.fmod(7.0, 3.0) == _math.fmod(7.0, 3.0)
    assert math.remainder(7.0, 3.0) == _math.remainder(7.0, 3.0)


def test_special_integer():
    assert math.factorial(6) == 720
    assert math.gcd(54, 24) == 6
    assert math.lcm(4, 6) == 12
    # Direct equality is False due to binary float rounding, but isclose is True by default
    assert (0.1 + 0.2) != 0.3
    assert math.isclose(0.1 + 0.2, 0.3)
    assert math.isqrt(27) == 5
    assert math.prod([1, 2, 3, 4]) == 24
    assert math.perm(5, 2) == _math.perm(5, 2)
    assert math.comb(5, 2) == 10


def test_angle_conversions():
    assert math.degrees(_math.pi) == 180.0
    assert math.radians(180.0) == _math.pi


def test_utilities_and_fp():
    assert math.isnan(_math.nan)
    assert math.isinf(_math.inf)
    assert math.isfinite(1.23)
    assert math.copysign(3.0, -1.0) == -3.0
    assert math.hypot(3.0, 4.0) == 5.0
    assert math.dist((0, 0), (3, 4)) == 5.0
    m, e = math.frexp(8.0)
    assert (m, e) == _math.frexp(8.0)
    assert math.ldexp(0.5, 4) == 8.0
    frac, integ = math.modf(3.5)
    assert (frac, integ) == _math.modf(3.5)
    assert math.nextafter(1.0, 2.0) == _math.nextafter(1.0, 2.0)
    assert math.ulp(1.0) == _math.ulp(1.0)


def test_special_functions():
    assert math.erf(0.0) == 0.0
    assert math.erfc(0.0) == 1.0
    assert math.gamma(5.0) == _math.gamma(5.0)
    assert math.lgamma(5.0) == _math.lgamma(5.0)


def test_fsum_and_exp2():
    """fsum() was missing from the FFI math wrapper entirely (the pure
    math overlay has it), and exp2() only exists natively in Python
    3.11+ - the wrapper now exposes both with a fallback."""
    assert math.fsum([0.1, 0.2, 0.3]) == _math.fsum([0.1, 0.2, 0.3])
    assert math.exp2(3) == 8.0
