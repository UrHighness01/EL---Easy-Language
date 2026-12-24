"""Regression test: the pure EL math module only ever defined its
constants as PI/E/TAU (uppercase) - math.pi/math.e/math.tau, the names
Python's real math module actually uses, didn't exist at all, so any
EL program doing `math.pi` under EL_PURE_STDLIB crashed with "Attribute
'pi' not found". math.inf/math.nan and isnan()/isinf()/isfinite() were
also missing entirely.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_math_pi(monkeypatch):
    env = run("""
import math
r = math.pi
""", monkeypatch)
    assert abs(env["r"] - 3.141592653589793) < 1e-12


def test_math_e_and_tau(monkeypatch):
    env = run("""
import math
re = math.e
rtau = math.tau
""", monkeypatch)
    assert abs(env["re"] - 2.718281828459045) < 1e-12
    assert abs(env["rtau"] - 6.283185307179586) < 1e-12


def test_uppercase_aliases_still_work(monkeypatch):
    env = run("""
import math
r = math.PI
""", monkeypatch)
    assert abs(env["r"] - 3.141592653589793) < 1e-12


def test_math_inf_and_nan(monkeypatch):
    env = run("""
import math
is_inf = math.isinf(math.inf)
is_nan = math.isnan(math.nan)
is_finite = math.isfinite(1.0)
not_finite_inf = math.isfinite(math.inf)
not_finite_nan = math.isfinite(math.nan)
""", monkeypatch)
    assert env["is_inf"] is True
    assert env["is_nan"] is True
    assert env["is_finite"] is True
    assert env["not_finite_inf"] is False
    assert env["not_finite_nan"] is False


def test_negative_infinity(monkeypatch):
    env = run("""
import math
r = math.isinf(-math.inf)
""", monkeypatch)
    assert env["r"] is True
