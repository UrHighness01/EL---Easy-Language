"""Regression test: math.fabs/fmod/remainder/copysign/frexp/ldexp/
modf/degrees/radians/atan2 didn't dispatch to an EL instance's
__float__ (or __index__ for ldexp's integer exponent), same bug class
as the already-fixed log/sqrt/hypot/... and gcd/lcm/factorial/...
dispatch - the generic FFI boundary flattened the instance into a
dict before these functions ever saw it."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_fabs_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return -3.5
r = math.fabs(F())
""", monkeypatch)
    assert env["r"] == 3.5


def test_fmod_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.fmod(F(), 2)
""", monkeypatch)
    assert env["r"] == 1.5


def test_remainder_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.remainder(F(), 2)
""", monkeypatch)
    assert env["r"] == -0.5


def test_copysign_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.copysign(F(), -1)
""", monkeypatch)
    assert env["r"] == -3.5


def test_frexp_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.frexp(F())
""", monkeypatch)
    assert env["r"] == (0.875, 2)


def test_ldexp_dispatches_dunders(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.ldexp(F(), 2)
""", monkeypatch)
    assert env["r"] == 14.0


def test_modf_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.modf(F())
""", monkeypatch)
    assert env["r"] == (0.5, 3.0)


def test_degrees_radians_dispatch_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
d = math.degrees(F())
r = math.radians(F())
""", monkeypatch)
    assert abs(env["d"] - 200.53522829578813) < 1e-9
    assert abs(env["r"] - 0.061086523819801536) < 1e-9


def test_atan2_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.atan2(F(), F())
""", monkeypatch)
    assert abs(env["r"] - 0.7853981633974483) < 1e-12
