"""Regression tests: functools wrapper (both pure and FFI) was missing
reduce (pure only), itemgetter, namedtuple, recursive_repr, get_cache_token."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_reduce_pure(monkeypatch):
    env = run("""
import functools
def add(a, b):
    return a + b
r = functools.reduce(add, [1, 2, 3, 4])
""", monkeypatch, True)
    assert env["r"] == 10


def test_reduce_empty_no_initial_raises(monkeypatch):
    import pytest
    src = """
import functools
def add(a, b):
    return a + b
r = functools.reduce(add, [])
"""
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    with pytest.raises(Exception):
        interp.exec(Parser(Lexer(src).lex()).parse())


def test_itemgetter_pure(monkeypatch):
    env = run("""
import functools
get1 = functools.itemgetter(1)
r = get1([10, 20, 30])
""", monkeypatch, True)
    assert env["r"] == 20


def test_itemgetter_ffi(monkeypatch):
    env = run("""
import functools
get1 = functools.itemgetter(1)
r = get1([10, 20, 30])
""", monkeypatch, False)
    assert env["r"] == 20


def test_namedtuple_via_functools_pure(monkeypatch):
    env = run("""
import functools
Point = functools.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
r = p.x + p.y
""", monkeypatch, True)
    assert env["r"] == 3


def test_recursive_repr_pure(monkeypatch):
    env = run("""
import functools
@functools.recursive_repr()
def show(x):
    return str(x)
r = show(5)
""", monkeypatch, True)
    assert env["r"] == "5"
