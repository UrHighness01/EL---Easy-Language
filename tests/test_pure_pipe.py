"""Tests for pure EL pipe module (pure_stdlib/pipe.el)."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_pipe_single(monkeypatch):
    env = run("""import pipe
def double(x):
    return x * 2
r = pipe.pipe(5, double)
""", monkeypatch)
    assert env["r"] == 10

def test_pipe_multiple(monkeypatch):
    env = run("""import pipe
def double(x):
    return x * 2
def add1(x):
    return x + 1
r = pipe.pipe(5, double, add1)
""", monkeypatch)
    assert env["r"] == 11

def test_compose(monkeypatch):
    env = run("""import pipe
def double(x):
    return x * 2
def add1(x):
    return x + 1
f = pipe.compose(double, add1)
r = f(5)
""", monkeypatch)
    assert env["r"] == 12

def test_curry(monkeypatch):
    env = run("""import pipe
def add(a, b):
    return a + b
add5 = pipe.curry(add, 5)
r = add5(3)
""", monkeypatch)
    assert env["r"] == 8

def test_tap(monkeypatch):
    env = run("""import pipe
side = []
def collect(x):
    append(side, x)
f = pipe.tap(collect)
r = f(42)
""", monkeypatch)
    assert env["r"] == 42

def test_flow(monkeypatch):
    env = run("""import pipe
def double(x):
    return x * 2
def add1(x):
    return x + 1
r = pipe.flow(5, double, add1)
""", monkeypatch)
    assert env["r"] == 11

def test_once(monkeypatch):
    env = run("""import pipe
call_count = []
def expensive(x):
    append(call_count, x)
    return x * x
memo = pipe.once(expensive)
r1 = memo(5)
r2 = memo(5)
c = len(call_count)
""", monkeypatch)
    assert env["r1"] == 25
    assert env["r2"] == 25
    assert env["c"] >= 1


def test_once_distinguishes_types_with_same_text(monkeypatch):
    # once() keyed its cache by str(x), so 1 and "1" collided and the
    # second call returned the cached result for the first argument.
    env = run("""import pipe
calls = []
def f(x):
    append(calls, x)
    return type(x)
memo = pipe.once(f)
r1 = memo(1)
r2 = memo("1")
n = len(calls)
""", monkeypatch)
    assert env["r1"] == "int"
    assert env["r2"] == "str"
    assert env["n"] == 2
