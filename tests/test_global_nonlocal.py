"""Tests for global and nonlocal statements."""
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


# ── global ────────────────────────────────────────────────────────────────────

def test_global_write():
    """global x allows writing to module-level variable."""
    env = run("""
count = 0
def increment():
    global count
    count = count + 1
increment()
increment()
""")
    assert env["count"] == 2


def test_global_read_without_decl():
    """Functions can read globals without declaring them."""
    env = run("""
x = 10
def get_x():
    return x
result = get_x()
""")
    assert env["result"] == 10


def test_global_create_new():
    """global allows creating a new global from inside a function."""
    env = run("""
def make_global():
    global new_var
    new_var = 42
make_global()
""")
    assert env["new_var"] == 42


def test_global_multiple():
    """global with multiple names."""
    env = run("""
a = 1
b = 2
def swap():
    global a, b
    tmp = a
    a = b
    b = tmp
swap()
""")
    assert env["a"] == 2
    assert env["b"] == 1


def test_global_inside_nested():
    """global reaches the true global scope, not enclosing function."""
    env = run("""
x = 0
def outer():
    def inner():
        global x
        x = 99
    inner()
outer()
""")
    assert env["x"] == 99


# ── nonlocal ─────────────────────────────────────────────────────────────────

def test_nonlocal_write():
    """nonlocal allows writing to enclosing function's variable."""
    env = run("""
def make_counter():
    count = 0
    def inc():
        nonlocal count
        count = count + 1
        return count
    return inc

c = make_counter()
a = c()
b = c()
c2 = c()
""")
    assert env["a"] == 1
    assert env["b"] == 2
    assert env["c2"] == 3


def test_nonlocal_two_levels():
    """nonlocal finds the nearest enclosing scope that defines the variable."""
    env = run("""
def outer():
    x = 10
    def middle():
        x = 20
        def inner():
            nonlocal x
            x = 30
        inner()
        return x
    return middle()
result = outer()
""")
    assert env["result"] == 30


def test_nonlocal_multiple():
    """nonlocal with multiple names."""
    env = run("""
def adder(n):
    total = 0
    calls = 0
    def add(v):
        nonlocal total, calls
        total = total + v
        calls = calls + 1
    add(5)
    add(3)
    return [total, calls]
result = adder(0)
""")
    assert env["result"] == [8, 2]


def test_global_explicit_vs_local_new_name():
    """global affects the declared name; different names are unaffected."""
    env = run("""
x = 1
def set_global():
    global x
    x = 100
def read_other():
    y = 999  # y is a new local variable, doesn't conflict with x
    return y
set_global()
local_val = read_other()
""")
    assert env["x"] == 100
    assert env["local_val"] == 999


def test_global_assignment_inside_nested_for_loop_reaches_module_scope():
    """`global x` declared at a function's top, then assigned only from
    inside a `for` loop nested in that function, previously never
    reached the real module-level `x` - a `for` loop body runs in its
    own fresh block-scope Env (to hold the loop variable), whose own
    _global_names starts out empty, so Env.assign()'s global check only
    looked at that nested Env and fell through to creating a brand new
    shadowing local inside the loop instead. (`while`/`if` bodies
    happened to work already, since they reuse the declaring Env
    directly rather than creating a child Env.)
    """
    env = run("""
counter = 0
def worker():
    global counter
    for _ in range(5):
        counter += 1
worker()
""")
    assert env["counter"] == 5


def test_nonlocal_assignment_inside_nested_for_loop_reaches_enclosing_scope():
    env = run("""
def outer():
    total = 0
    def inner():
        nonlocal total
        for i in range(5):
            total += i
    inner()
    return total
result = outer()
""")
    assert env["result"] == 10
