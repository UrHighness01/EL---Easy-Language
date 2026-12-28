"""Tests for pure EL math module (math.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STD_MATH", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_gcd(monkeypatch):
    env = run("""
import math
g = math.gcd(48, 18)
""", monkeypatch)
    assert env["g"] == 6


def test_lcm(monkeypatch):
    env = run("""
import math
l = math.lcm(4, 6)
""", monkeypatch)
    assert env["l"] == 12


def test_clamp_within(monkeypatch):
    env = run("""
import math
v = math.clamp(5, 0, 10)
""", monkeypatch)
    assert env["v"] == 5


def test_clamp_below(monkeypatch):
    env = run("""
import math
v = math.clamp(-5, 0, 10)
""", monkeypatch)
    assert env["v"] == 0


def test_clamp_above(monkeypatch):
    env = run("""
import math
v = math.clamp(15, 0, 10)
""", monkeypatch)
    assert env["v"] == 10


def test_mean(monkeypatch):
    env = run("""
import math
m = math.mean([2, 4, 6, 8])
""", monkeypatch)
    assert env["m"] == 5.0


def test_sign_positive(monkeypatch):
    env = run("""
import math
s = math.sign(42)
""", monkeypatch)
    assert env["s"] == 1


def test_sign_negative(monkeypatch):
    env = run("""
import math
s = math.sign(-7)
""", monkeypatch)
    assert env["s"] == -1


def test_sign_zero(monkeypatch):
    env = run("""
import math
s = math.sign(0)
""", monkeypatch)
    assert env["s"] == 0


def test_lerp(monkeypatch):
    env = run("""
import math
v = math.lerp(0, 10, 0.5)
""", monkeypatch)
    assert env["v"] == 5.0


def test_ipow(monkeypatch):
    env = run("""
import math
v = math.ipow(2, 10)
""", monkeypatch)
    assert env["v"] == 1024


def test_median(monkeypatch):
    env = run("""
import math
m = math.median([3, 1, 4, 1, 5])
""", monkeypatch)
    assert env["m"] == 3


def test_isclose(monkeypatch):
    env = run("""
import math
t = math.isclose(1.0, 1.0)
f = math.isclose(1.0, 2.0)
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_fsum(monkeypatch):
    env = run("""
import math
s = math.fsum([0.1, 0.2, 0.3])
""", monkeypatch)
    assert abs(env["s"] - 0.6) < 1e-9


def test_map_range(monkeypatch):
    env = run("""
import math
v = math.map_range(5, 0, 10, 0, 100)
""", monkeypatch)
    assert env["v"] == 50.0


def test_ceil_floor_trunc_dispatch_dunders(monkeypatch):
    # Regression: ceil()/floor()/trunc() in the pure-EL math module
    # never checked for a class's own __ceil__/__floor__/__trunc__
    # dunder at all (unlike Python's real math.ceil/floor/trunc, which
    # dispatch these specifically) - they always called int(x)
    # unconditionally, so a class defining only e.g. __ceil__ (not
    # __int__) broke instead of using it.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer("""
import math

class Temp:
    def __init__(c):
        self.c = c
    def __ceil__():
        return 4
    def __floor__():
        return 3
    def __trunc__():
        return 3

t = Temp(3.7)
r_ceil = math.ceil(t)
r_floor = math.floor(t)
r_trunc = math.trunc(t)
""")
    tokens = lexer.lex()
    ast = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(ast)
    assert interp.env.get("r_ceil") == 4
    assert interp.env.get("r_floor") == 3
    assert interp.env.get("r_trunc") == 3


def test_ceil_floor_trunc_still_work_on_plain_floats(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer("""
import math
r_ceil = math.ceil(3.2)
r_floor = math.floor(3.8)
r_trunc = math.trunc(3.8)
""")
    tokens = lexer.lex()
    ast = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(ast)
    assert interp.env.get("r_ceil") == 4
    assert interp.env.get("r_floor") == 3
    assert interp.env.get("r_trunc") == 3


def test_isqrt(monkeypatch):
    """math.isqrt() was missing entirely."""
    env = run("""
import math
r_exact = math.isqrt(9)
r_floor = math.isqrt(10)
r_zero = math.isqrt(0)
""", monkeypatch)
    assert env["r_exact"] == 3
    assert env["r_floor"] == 3
    assert env["r_zero"] == 0


def test_isqrt_negative_raises(monkeypatch):
    env = run("""
import math
caught = false
try:
    math.isqrt(-1)
except ValueError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_hypot(monkeypatch):
    """math.hypot() was missing entirely."""
    env = run("""
import math
r = math.hypot(3, 4)
r_three_args = math.hypot(2, 3, 6)
""", monkeypatch)
    assert env["r"] == 5.0
    assert abs(env["r_three_args"] - 7.0) < 1e-9


def test_dist(monkeypatch):
    """math.dist() was missing entirely."""
    env = run("""
import math
r = math.dist((0, 0), (3, 4))
""", monkeypatch)
    assert env["r"] == 5.0


def test_prod(monkeypatch):
    """math.prod() was missing entirely."""
    env = run("""
import math
r = math.prod([1, 2, 3, 4])
r_with_start = math.prod([1, 2, 3], 10)
""", monkeypatch)
    assert env["r"] == 24
    assert env["r_with_start"] == 60


def test_remainder(monkeypatch):
    """math.remainder() was missing entirely - unlike fmod()/'%', its
    result can be negative even when x is positive."""
    env = run("""
import math
r = math.remainder(10, 3)
r_negative = math.remainder(5, 3)
""", monkeypatch)
    assert env["r"] == 1
    assert env["r_negative"] == -1


def test_inverse_hyperbolic_functions(monkeypatch):
    env = run("""
import math
a = math.asinh(1)
b = math.acosh(2)
c = math.atanh(0.5)
""", monkeypatch)
    assert abs(env["a"] - 0.881373587019543) < 1e-6
    assert abs(env["b"] - 1.3169578969248168) < 1e-6
    assert abs(env["c"] - 0.5493061443340549) < 1e-6


def test_expm1_and_log1p_small(monkeypatch):
    env = run("""
import math
a = math.expm1(0.001)
b = math.log1p(0.001)
""", monkeypatch)
    assert abs(env["a"] - 0.0010005001667083417) < 1e-9
    assert abs(env["b"] - 0.0009995003330835331) < 1e-9


def test_ldexp_and_frexp(monkeypatch):
    env = run("""
import math
a = math.ldexp(3, 2)
b = math.frexp(8)
""", monkeypatch)
    assert env["a"] == 12.0
    assert env["b"][0] == 0.5
    assert env["b"][1] == 4


def test_erf(monkeypatch):
    env = run("""
import math
a = math.erf(0.5)
b = math.erf(-0.5)
""", monkeypatch)
    assert abs(env["a"] - 0.5204998778130465) < 1e-6
    assert abs(env["b"] + 0.5204998778130465) < 1e-6


def test_gamma_and_lgamma(monkeypatch):
    env = run("""
import math
a = math.gamma(5)
b = math.lgamma(5)
c = math.gamma(0.5)
""", monkeypatch)
    assert abs(env["a"] - 24.0) < 1e-3
    assert abs(env["b"] - 3.178053830347945) < 1e-4
    assert abs(env["c"] - 1.7724538509055159) < 1e-5


def test_missing_math_functions_now_present(monkeypatch):
    """nextafter/ulp/exp2/cbrt/erfc were missing entirely from the pure
    math overlay even though el/stdlib/math.py (the FFI version) exposes
    them, so code that worked under the FFI math module raised
    AttributeError when EL_PURE_STDLIB=1 selected the pure overlay."""
    env = run("""
import math
a = math.nextafter(1.0, 2.0)
b = math.ulp(1.0)
c = math.exp2(3)
d = math.cbrt(27)
e = math.erfc(0.0)
""", monkeypatch)
    assert env["a"] == 1.0000000000000002
    assert env["b"] == 2.220446049250313e-16
    assert env["c"] == 8.0
    assert abs(env["d"] - 3.0) < 1e-6
    assert abs(env["e"] - 1.0) < 1e-6


def test_copysign_negative_zero_keeps_sign(monkeypatch):
    """copysign() checked the sign with `y < 0`, but `-0.0 < 0` is False
    in Python/EL, so math.copysign(1.5, -0.0) wrongly returned +1.5
    instead of -1.5 - unlike Python's math.copysign, which inspects the
    sign bit."""
    env = run("""
import math
a = math.copysign(1.5, -0.0)
b = math.copysign(1.5, 0.0)
""", monkeypatch)
    assert str(env["a"]) == "-1.5"
    assert str(env["b"]) == "1.5"


def test_isclose_infinities_match_cpython(monkeypatch):
    """isclose() fell through to the tolerance formula for infinities:
    diff = inf and max(|a|, |b|) * rel_tol = inf, so inf compared <= inf
    and returned True against any finite value and against -inf, while
    isclose(inf, inf) computed inf - inf = nan and returned False -
    the opposite of CPython, where isclose(inf, inf) is True and
    isclose(inf, 1.0) / isclose(inf, -inf) are False."""
    env = run("""
import math
same = math.isclose(math.inf, math.inf)
vs_finite = math.isclose(math.inf, 1.0)
vs_neginf = math.isclose(math.inf, -math.inf)
nan_nan = math.isclose(math.nan, math.nan)
""", monkeypatch)
    assert env["same"] is True
    assert env["vs_finite"] is False
    assert env["vs_neginf"] is False
    assert env["nan_nan"] is False


def test_log_sqrt_and_acosh_infinity_terminate(monkeypatch):
    """math.log(inf) looped forever (temp = temp / E stayed inf), which
    also hung acosh(inf)/asinh(inf) through their sqrt/log calls, and
    sqrt(inf) returned nan from its Newton iteration. CPython returns
    inf for all of these (and -inf for log(inf, 0.5), nan for
    log(inf, inf))."""
    env = run("""
import math
a = math.log(math.inf)
b = math.log(math.inf, 0.5)
c = math.log(math.inf, math.inf)
d = math.sqrt(math.inf)
e = math.acosh(math.inf)
f = math.asinh(math.inf)
""", monkeypatch)
    assert env["a"] == float("inf")
    assert env["b"] == float("-inf")
    assert env["c"] != env["c"]  # nan
    assert env["d"] == float("inf")
    assert env["e"] == float("inf")
    assert env["f"] == float("inf")


def test_tanh_saturates_without_overflow(monkeypatch):
    """tanh(1000) evaluated exp(1000), which overflowed, instead of
    returning the saturated +/-1.0 like CPython."""
    env = run("""
import math
a = math.tanh(1000.0)
b = math.tanh(-1000.0)
c = math.tanh(0.0)
""", monkeypatch)
    assert env["a"] == 1.0
    assert env["b"] == -1.0
    assert env["c"] == 0.0


def test_pow_negative_and_zero_exponents(monkeypatch):
    """math.pow(2.0, -3.0) delegated to ipow(), which rejects negative
    exponents, and math.pow(0.0, 0.0) raised instead of returning 1.0."""
    env = run("""
import math
a = math.pow(2.0, -3.0)
b = math.pow(-2.0, -2.0)
c = math.pow(0.0, 0.0)
d = math.pow(0.0, 2.0)
""", monkeypatch)
    assert env["a"] == 0.125
    assert env["b"] == 0.25
    assert env["c"] == 1.0
    assert env["d"] == 0.0


def test_isqrt_large_integer(monkeypatch):
    """isqrt() seeded itself with int(n ** 0.5), which raised OverflowError
    for integers too large to convert to float despite the docstring
    promising exact results for arbitrarily large integers."""
    env = run("""
import math
r = math.isqrt(10 ** 400)
small = math.isqrt(10)
zero = math.isqrt(0)
""", monkeypatch)
    assert env["r"] == 10 ** 200
    assert env["small"] == 3
    assert env["zero"] == 0


def test_nan_propagation(monkeypatch):
    """sin/cos/atan/exp(nan) returned 0.0/1.0/0.0/1.0 instead of nan
    because the nan comparisons made the Taylor loops exit immediately."""
    env = run("""
import math
s = math.sin(math.nan)
c = math.cos(math.nan)
a = math.atan(math.nan)
e = math.exp(math.nan)
q = math.sqrt(math.nan)
""", monkeypatch)
    for key in ("s", "c", "a", "e", "q"):
        assert env[key] != env[key], key
