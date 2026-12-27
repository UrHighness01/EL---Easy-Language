"""Tests for pure EL functional module (fn.el)."""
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


def test_identity(monkeypatch):
    env = run("""
import fn
r = fn.identity(42)
""", monkeypatch)
    assert env["r"] == 42


def test_constant(monkeypatch):
    env = run("""
import fn
c = fn.constant(5)
r1 = c()
r2 = c(1, 2, 3)
""", monkeypatch)
    assert env["r1"] == 5
    assert env["r2"] == 5


def test_complement(monkeypatch):
    env = run("""
import fn

def is_even(x):
    return x % 2 == 0

is_odd = fn.complement(is_even)
r1 = is_odd(3)
r2 = is_odd(4)
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False


def test_negate_multi_arg(monkeypatch):
    env = run("""
import fn

def both_positive(a, b):
    return a > 0 and b > 0

not_both_positive = fn.negate(both_positive)
r1 = not_both_positive(1, 2)
r2 = not_both_positive(-1, 2)
""", monkeypatch)
    assert env["r1"] is False
    assert env["r2"] is True


def test_spread_unpacks_every_element_not_just_the_first(monkeypatch):
    # spread(fn) must behave like fn(*args): calling the wrapped function
    # with every element of the list as its own positional argument, not
    # only args[0] (which would silently drop the rest of the arguments
    # for any fn taking more than one parameter).
    env = run("""
import fn

def add3(a, b, c):
    return a + b + c

s = fn.spread(add3)
r = s([1, 2, 3])
""", monkeypatch)
    assert env["r"] == 6


def test_spread_single_arg_function(monkeypatch):
    env = run("""
import fn
s = fn.spread(fn.identity)
r = s([7])
""", monkeypatch)
    assert env["r"] == 7


def test_spread_too_few_args_raises(monkeypatch):
    with pytest.raises(Exception):
        run("""
import fn

def add3(a, b, c):
    return a + b + c

s = fn.spread(add3)
r = s([1])
""", monkeypatch)


def test_apply_twice(monkeypatch):
    env = run("""
import fn

def inc(x):
    return x + 1

r = fn.apply_twice(inc)(5)
""", monkeypatch)
    assert env["r"] == 7


def test_thrice(monkeypatch):
    env = run("""
import fn

def inc(x):
    return x + 1

r = fn.thrice(inc)(5)
""", monkeypatch)
    assert env["r"] == 8


def test_memoize_caches_result(monkeypatch):
    env = run("""
import fn

calls = []

def slow(x):
    calls.append(x)
    return x * 2

m = fn.memoize(slow)
r1 = m(3)
r2 = m(3)
call_count = len(calls)
""", monkeypatch)
    assert env["r1"] == 6
    assert env["r2"] == 6
    assert env["call_count"] == 1
