"""Tests for __dunder__ operator dispatch on EL class instances."""
from __future__ import annotations
import pytest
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


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


# ── __add__ ──────────────────────────────────────────────────────────────────

def test_dunder_add():
    env = run("""
class Vec:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __add__(other):
        return Vec(self.x + other.x, self.y + other.y)

a = Vec(1, 2)
b = Vec(3, 4)
c = a + b
""")
    c = env["c"]
    assert c.fields["x"] == 4
    assert c.fields["y"] == 6


def test_dunder_sub():
    env = run("""
class Vec:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __sub__(other):
        return Vec(self.x - other.x, self.y - other.y)

a = Vec(5, 3)
b = Vec(2, 1)
c = a - b
""")
    c = env["c"]
    assert c.fields["x"] == 3
    assert c.fields["y"] == 2


def test_dunder_mul():
    env = run("""
class Scalar:
    def __init__(v):
        self.v = v
    def __mul__(other):
        return Scalar(self.v * other.v)

a = Scalar(3)
b = Scalar(4)
c = a * b
""")
    assert env["c"].fields["v"] == 12


# ── __eq__ / __ne__ ──────────────────────────────────────────────────────────

def test_dunder_eq():
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __eq__(other):
        return self.x == other.x and self.y == other.y

a = Point(1, 2)
b = Point(1, 2)
c = Point(1, 3)
eq = a == b
ne = a == c
""")
    assert env["eq"] is True
    assert env["ne"] is False


def test_dunder_ne():
    env = run("""
class Token:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v

a = Token('x')
b = Token('y')
result = a != b
""")
    # __ne__ falls back to not __eq__ when __ne__ not defined
    assert env["result"] is True


# ── __lt__ / __le__ / __gt__ / __ge__ ────────────────────────────────────────

def test_dunder_lt():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v

a = Num(2)
b = Num(5)
result = a < b
""")
    assert env["result"] is True


def test_dunder_gt():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __gt__(other):
        return self.v > other.v

a = Num(10)
b = Num(3)
result = a > b
""")
    assert env["result"] is True


def test_dunder_le():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __le__(other):
        return self.v <= other.v

a = Num(3)
b = Num(3)
result = a <= b
""")
    assert env["result"] is True


def test_dunder_ge():
    env = run("""
class Num:
    def __init__(v):
        self.v = v
    def __ge__(other):
        return self.v >= other.v

a = Num(5)
b = Num(3)
result = a >= b
""")
    assert env["result"] is True


# ── __len__ ───────────────────────────────────────────────────────────────────

def test_dunder_len():
    env = run("""
class Bag:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)

b = Bag([1, 2, 3])
result = len(b)
""")
    assert env["result"] == 3


def test_dunder_len_bool():
    """__len__ influences truthiness via len()."""
    env = run("""
class Bag:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)

empty = Bag([])
full = Bag([1])
a = len(empty)
b = len(full)
""")
    assert env["a"] == 0
    assert env["b"] == 1


# ── __contains__ ─────────────────────────────────────────────────────────────

def test_dunder_contains():
    env = run("""
class WordSet:
    def __init__(words):
        self.words = words
    def __contains__(item):
        return item in self.words

ws = WordSet(['hello', 'world'])
a = 'hello' in ws
b = 'foo' in ws
""")
    assert env["a"] is True
    assert env["b"] is False


# ── __str__ ──────────────────────────────────────────────────────────────────

def test_dunder_str():
    """str() dispatches __str__ on EL instances."""
    env = run("""
class Color:
    def __init__(name):
        self.name = name
    def __str__():
        return 'Color(' + self.name + ')'

c = Color('red')
result = str(c)
""")
    assert env["result"] == "Color(red)"


# ── fallback (no dunder defined) ─────────────────────────────────────────────

def test_no_dunder_add_raises():
    """Adding instances without __add__ raises TypeError."""
    env = run("""
class Bare:
    def __init__():
        pass
caught = false
try:
    a = Bare()
    b = Bare()
    c = a + b
except TypeError:
    caught = true
""")
    assert env["caught"] is True
