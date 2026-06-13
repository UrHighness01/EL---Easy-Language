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
