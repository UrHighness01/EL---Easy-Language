"""Tests for functools stdlib module."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_reduce_sum():
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce(add, [1, 2, 3, 4, 5])
""")
    assert env["total"] == 15


def test_reduce_with_initial():
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce(add, [1, 2, 3], 100)
""")
    assert env["total"] == 106


def test_reduce_product():
    env = run("""
import functools
def mul(a, b):
    return a * b
result = functools.reduce(mul, [1, 2, 3, 4, 5])
""")
    assert env["result"] == 120


def test_partial_basic():
    env = run("""
import functools
def add(a, b):
    return a + b
add5 = functools.partial(add, 5)
r = add5(10)
""")
    assert env["r"] == 15


def test_partial_multiple_frozen():
    env = run("""
import functools
def sub(a, b, c):
    return a - b - c
sub_from_100 = functools.partial(sub, 100)
r = sub_from_100(30, 10)
""")
    # 100 - 30 - 10 = 60
    assert env["r"] == 60


def test_partial_called_twice():
    env = run("""
import functools
def add(a, b):
    return a + b
add10 = functools.partial(add, 10)
r1 = add10(1)
r2 = add10(5)
""")
    assert env["r1"] == 11
    assert env["r2"] == 15


def test_reduce_string_concat():
    env = run("""
import functools
def concat(a, b):
    return a + b
s = functools.reduce(concat, ['a', 'b', 'c', 'd'])
""")
    assert env["s"] == "abcd"
