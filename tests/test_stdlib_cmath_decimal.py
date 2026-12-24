"""Regression test: cmath and decimal weren't implemented at all
("Module 'cmath'/'decimal' not found"). Since EL already supports real
complex-number literals (4j, 3+4j, ...), a cmath module to go with them
is a natural gap; decimal.Decimal gives exact decimal arithmetic,
unlike float.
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


def test_cmath_constants(monkeypatch):
    env = run("""
import cmath
r_pi = cmath.pi
r_e = cmath.e
""", monkeypatch)
    assert abs(env["r_pi"] - 3.141592653589793) < 1e-12
    assert abs(env["r_e"] - 2.718281828459045) < 1e-12


def test_cmath_sqrt_of_negative_number(monkeypatch):
    env = run("""
import cmath
r = cmath.sqrt(-1)
""", monkeypatch)
    assert env["r"] == 1j


def test_cmath_polar_rect_roundtrip(monkeypatch):
    env = run("""
import cmath
z = 3 + 4j
r, phi = cmath.polar(z)
back = cmath.rect(r, phi)
""", monkeypatch)
    assert abs(env["back"] - complex(3, 4)) < 1e-9


def test_decimal_exact_arithmetic(monkeypatch):
    env = run("""
from decimal import Decimal
a = Decimal("1.1")
b = Decimal("2.2")
r = a + b
""", monkeypatch)
    assert str(env["r"]) == "3.3"


def test_decimal_getcontext_precision(monkeypatch):
    env = run("""
from decimal import getcontext
ctx = getcontext()
r = ctx.prec > 0
""", monkeypatch)
    assert env["r"] is True
