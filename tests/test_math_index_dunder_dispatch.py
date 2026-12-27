"""Regression test: math.gcd/lcm/factorial/isqrt/perm/comb didn't
dispatch to an EL instance's __index__ - the generic FFI boundary
flattened the instance into a dict before these functions ever saw it,
crashing with "'dict' object cannot be interpreted as an integer"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_gcd_lcm_with_index_dunder(monkeypatch):
    env = run("""
import math

class Idx:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

r1 = math.gcd(Idx(12), 8)
r2 = math.lcm(Idx(12), 8)
""", monkeypatch)
    assert env["r1"] == 4
    assert env["r2"] == 24


def test_factorial_isqrt_perm_comb_with_index_dunder(monkeypatch):
    env = run("""
import math

class Idx:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

r1 = math.factorial(Idx(5))
r2 = math.isqrt(Idx(10))
r3 = math.comb(Idx(5), Idx(2))
r4 = math.perm(Idx(5), Idx(2))
r5 = math.perm(Idx(5))
""", monkeypatch)
    assert env["r1"] == 120
    assert env["r2"] == 3
    assert env["r3"] == 10
    assert env["r4"] == 20
    assert env["r5"] == 120


def test_plain_ints_still_work(monkeypatch):
    env = run("""
import math
r1 = math.gcd(12, 8)
r2 = math.factorial(6)
""", monkeypatch)
    assert env["r1"] == 4
    assert env["r2"] == 720
