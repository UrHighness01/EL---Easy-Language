"""Tests for set_utils, math_extra, ranking modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_math_clamp(monkeypatch):
    env = run("import math_extra\nr = math_extra.clamp(15, 0, 10)", monkeypatch)
    assert env["r"] == 10

def test_math_lerp(monkeypatch):
    env = run("import math_extra\nr = math_extra.lerp(0, 10, 0.5)", monkeypatch)
    assert abs(env["r"] - 5) < 0.001

def test_math_is_even(monkeypatch):
    env = run("import math_extra\nr = math_extra.is_even(4)", monkeypatch)
    assert env["r"] is True

def test_math_is_odd(monkeypatch):
    env = run("import math_extra\nr = math_extra.is_odd(7)", monkeypatch)
    assert env["r"] is True

def test_math_factorial(monkeypatch):
    env = run("import math_extra\nr = math_extra.factorial(5)", monkeypatch)
    assert env["r"] == 120

def test_math_gcd(monkeypatch):
    env = run("import math_extra\nr = math_extra.gcd(12, 8)", monkeypatch)
    assert env["r"] == 4

def test_math_lcm(monkeypatch):
    env = run("import math_extra\nr = math_extra.lcm(6, 8)", monkeypatch)
    assert env["r"] == 24

def test_math_gcd_negative_args(monkeypatch):
    # gcd must always return a non-negative result, matching Python's math.gcd,
    # regardless of the sign of either input.
    env = run("""
import math_extra
a = math_extra.gcd(-12, 8)
b = math_extra.gcd(12, -8)
c = math_extra.gcd(-12, -8)
""", monkeypatch)
    assert env["a"] == 4
    assert env["b"] == 4
    assert env["c"] == 4

def test_math_lcm_negative_args(monkeypatch):
    # lcm must always return a non-negative result, matching Python's math.lcm.
    env = run("""
import math_extra
a = math_extra.lcm(-4, 6)
b = math_extra.lcm(0, 0)
c = math_extra.lcm(0, 5)
""", monkeypatch)
    assert env["a"] == 12
    assert env["b"] == 0
    assert env["c"] == 0

def test_math_sign_pos(monkeypatch):
    env = run("import math_extra\nr = math_extra.sign(42)", monkeypatch)
    assert env["r"] == 1

def test_math_sign_zero(monkeypatch):
    env = run("import math_extra\nr = math_extra.sign(0)", monkeypatch)
    assert env["r"] == 0

def test_ranking_rank(monkeypatch):
    env = run("import ranking\nr = ranking.rank([3, 1, 2])\ns = r[\"sorted\"]\nc = len(s)", monkeypatch)
    assert env["c"] == 3

def test_ranking_rank_assigns_rank_field(monkeypatch):
    env = run("import ranking\nr = ranking.rank([3, 1, 2])\ns = r[\"sorted\"]\nranks = [s[0][\"rank\"], s[1][\"rank\"], s[2][\"rank\"]]", monkeypatch)
    assert env["ranks"] == [1, 2, 3]

def test_ranking_rank_ties_share_rank(monkeypatch):
    env = run(
        "import ranking\n"
        "r = ranking.rank([5, 5, 2], descending=true)\n"
        "s = r[\"sorted\"]\n"
        "ranks = [s[0][\"rank\"], s[1][\"rank\"], s[2][\"rank\"]]",
        monkeypatch,
    )
    assert env["ranks"] == [1, 1, 3]

def test_math_map_range(monkeypatch):
    env = run("import math_extra\nr = math_extra.map_range(5, 0, 10, 0, 100)", monkeypatch)
    assert abs(env["r"] - 50) < 0.001
