"""Regression test: math.log/log2/log10/log1p/expm1/sqrt/pow/isnan/
isinf/isfinite/hypot didn't dispatch to an EL instance's __float__,
same bug class as the already-fixed __index__ dispatch for gcd/lcm/
factorial/isqrt/perm/comb - the generic FFI boundary flattened the
instance into a dict before these functions ever saw it."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_log_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.log(F())
""", monkeypatch)
    assert abs(env["r"] - 1.252762968495368) < 1e-12


def test_sqrt_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.sqrt(F())
""", monkeypatch)
    assert abs(env["r"] - 1.8708286933869707) < 1e-12


def test_isnan_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.5
r = math.isnan(F())
""", monkeypatch)
    assert env["r"] is False


def test_hypot_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 3.0
r = math.hypot(F(), F())
""", monkeypatch)
    assert abs(env["r"] - (3.0 * 2 ** 0.5)) < 1e-12


def test_pow_dispatches_float_dunder(monkeypatch):
    env = run("""
import math
class F:
    def __float__():
        return 2.0
r = math.pow(F(), F())
""", monkeypatch)
    assert env["r"] == 4.0
