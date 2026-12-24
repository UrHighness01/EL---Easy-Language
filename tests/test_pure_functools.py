"""Tests for pure EL functools module (functools.el)."""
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


def test_map_list(monkeypatch):
    env = run("""
import functools
def double(x):
    return x * 2
result = functools.map_list(double, [1, 2, 3, 4])
""", monkeypatch)
    assert env["result"] == [2, 4, 6, 8]


def test_filter_list(monkeypatch):
    env = run("""
import functools
def is_even(x):
    return x % 2 == 0
result = functools.filter_list(is_even, [1, 2, 3, 4, 5, 6])
""", monkeypatch)
    assert env["result"] == [2, 4, 6]


def test_reduce_list(monkeypatch):
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce_list(add, [1, 2, 3, 4, 5])
""", monkeypatch)
    assert env["total"] == 15


def test_reduce_with_initial(monkeypatch):
    env = run("""
import functools
def add(a, b):
    return a + b
total = functools.reduce_list(add, [1, 2, 3], 100)
""", monkeypatch)
    assert env["total"] == 106


def test_partial(monkeypatch):
    env = run("""
import functools
def add(a, b):
    return a + b
add5 = functools.partial(add, 5)
r = add5(10)
""", monkeypatch)
    assert env["r"] == 15


def test_compose(monkeypatch):
    env = run("""
import functools
def double(x):
    return x * 2
def add1(x):
    return x + 1
double_then_add1 = functools.compose(add1, double)
r = double_then_add1(5)
""", monkeypatch)
    assert env["r"] == 11


def test_identity(monkeypatch):
    env = run("""
import functools
v = functools.identity(42)
s = functools.identity('hello')
""", monkeypatch)
    assert env["v"] == 42
    assert env["s"] == "hello"


def test_constant(monkeypatch):
    env = run("""
import functools
always42 = functools.constant(42)
r1 = always42(1)
r2 = always42('anything')
""", monkeypatch)
    assert env["r1"] == 42
    assert env["r2"] == 42


def test_apply(monkeypatch):
    env = run("""
import functools
def add3(a, b, c):
    return a + b + c
r = functools.apply(add3, [1, 2, 3])
""", monkeypatch)
    assert env["r"] == 6


def test_total_ordering_from_lt_and_eq(monkeypatch):
    env = run("""
import functools

@functools.total_ordering
class Ord:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __lt__(other):
        return self.v < other.v

o1 = Ord(1)
o2 = Ord(2)
r_lt = o1 < o2
r_le = o1 <= o2
r_gt = o1 > o2
r_ge = o1 >= o2
r_eq_le = (Ord(1) <= Ord(1))
r_eq_ge = (Ord(1) >= Ord(1))
""", monkeypatch)
    assert env['r_lt'] is True
    assert env['r_le'] is True
    assert env['r_gt'] is False
    assert env['r_ge'] is False
    assert env['r_eq_le'] is True
    assert env['r_eq_ge'] is True


def test_total_ordering_from_le_and_eq(monkeypatch):
    env = run("""
import functools

@functools.total_ordering
class Ord:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __le__(other):
        return self.v <= other.v

r_lt = Ord(1) < Ord(2)
r_gt = Ord(2) > Ord(1)
r_ge = Ord(2) >= Ord(1)
""", monkeypatch)
    assert env['r_lt'] is True
    assert env['r_gt'] is True
    assert env['r_ge'] is True


def test_wraps_preserves_name(monkeypatch):
    env = run("""
import functools

def logged(f):
    @functools.wraps(f)
    def wrapper(*args):
        return f(*args)
    return wrapper

@logged
def add(a, b):
    return a + b

result = add(3, 4)
name = add.__name__
""", monkeypatch)
    assert env['result'] == 7
    assert env['name'] == 'add'


def test_wraps_stacked_decorators_preserve_original_name(monkeypatch):
    env = run("""
import functools

def logged(f):
    @functools.wraps(f)
    def wrapper(*args):
        return f(*args)
    return wrapper

def doubled(f):
    @functools.wraps(f)
    def wrapper(*args):
        return f(*args) * 2
    return wrapper

@logged
@doubled
def add(a, b):
    return a + b

result = add(3, 4)
name = add.__name__
""", monkeypatch)
    assert env['result'] == 14
    assert env['name'] == 'add'


def test_plain_function_name_attribute(monkeypatch):
    env = run("""
def foo():
    pass
name = foo.__name__
""", monkeypatch)
    assert env['name'] == 'foo'
