"""Tests for pure EL fractions module (fractions.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_construction_reduces(monkeypatch):
    env = run("""
from fractions import Fraction
f = Fraction(2, 4)
num = f.numerator
den = f.denominator
""", monkeypatch)
    assert env['num'] == 1
    assert env['den'] == 2


def test_negative_denominator_normalized(monkeypatch):
    env = run("""
from fractions import Fraction
f = Fraction(1, -2)
num = f.numerator
den = f.denominator
""", monkeypatch)
    assert env['num'] == -1
    assert env['den'] == 2


def test_addition(monkeypatch):
    env = run("""
from fractions import Fraction
r = Fraction(1, 3) + Fraction(1, 6)
""", monkeypatch)
    f = env['r']
    assert f.get_attr('numerator') == 1
    assert f.get_attr('denominator') == 2


def test_multiplication_with_int(monkeypatch):
    env = run("""
from fractions import Fraction
r = Fraction(1, 3) * 2
""", monkeypatch)
    f = env['r']
    assert f.get_attr('numerator') == 2
    assert f.get_attr('denominator') == 3


def test_float_conversion(monkeypatch):
    env = run("""
from fractions import Fraction
r = float(Fraction(1, 4))
""", monkeypatch)
    assert env['r'] == 0.25


def test_str_representation(monkeypatch):
    env = run("""
from fractions import Fraction
s1 = str(Fraction(3, 4))
s2 = str(Fraction(4, 2))
""", monkeypatch)
    assert env['s1'] == "3/4"
    assert env['s2'] == "2"


def test_comparisons(monkeypatch):
    env = run("""
from fractions import Fraction
a = Fraction(1, 2) < Fraction(2, 3)
b = Fraction(1, 2) == Fraction(2, 4)
c = Fraction(3, 4) > Fraction(1, 2)
""", monkeypatch)
    assert env['a'] is True
    assert env['b'] is True
    assert env['c'] is True


def test_float_construction_exact(monkeypatch):
    env = run("""
from fractions import Fraction
f = Fraction(0.5)
num = f.numerator
den = f.denominator
""", monkeypatch)
    assert env['num'] == 1
    assert env['den'] == 2


def test_zero_denominator_raises(monkeypatch):
    with pytest.raises(Exception):
        run("""
from fractions import Fraction
f = Fraction(1, 0)
""", monkeypatch)


def test_fraction_string_constructor(monkeypatch):
    # Regression test: Fraction("3/4") / Fraction("0.5") crashed inside
    # _gcd ("'<' not supported between instances of 'str' and 'int'") -
    # the string form of the constructor wasn't implemented.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    code = """
import fractions
a = fractions.Fraction("3/4")
b = fractions.Fraction("  -7/8 ")
c = fractions.Fraction("0.5")
d = fractions.Fraction("1e3")
e = fractions.Fraction("42")
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    def frac(v):
        return (v.fields["numerator"], v.fields["denominator"])
    assert frac(interp.env.get("a")) == (3, 4)
    assert frac(interp.env.get("b")) == (-7, 8)
    assert frac(interp.env.get("c")) == (1, 2)
    assert frac(interp.env.get("d")) == (1000, 1)
    assert frac(interp.env.get("e")) == (42, 1)
