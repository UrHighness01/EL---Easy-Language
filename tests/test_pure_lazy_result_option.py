"""Tests for lazy, result, option modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_lazy_once(monkeypatch):
    env = run("""import lazy
calls = []
def comp():
    append(calls, 1)
    return 42
l = lazy.lazy(comp)
r1 = lazy.force(l)
r2 = lazy.force(l)
c = len(calls)
""", monkeypatch)
    assert env["r1"] == 42 and env["r2"] == 42 and env["c"] == 1

def test_result_ok(monkeypatch):
    env = run("import result\nr = result.ok(42)\nt = result.is_ok(r)\nv = result.get(r)", monkeypatch)
    assert env["t"] is True and env["v"] == 42

def test_result_err(monkeypatch):
    env = run("import result\nr = result.err(\"fail\")\nt = result.is_err(r)\ne = result.get_error(r)", monkeypatch)
    assert env["t"] is True and env["e"] == "fail"

def test_result_map(monkeypatch):
    env = run("""import result
def double(x):
    return x * 2
r = result.ok(21)
m = result.map(r, double)
v = result.get(m)
""", monkeypatch)
    assert env["v"] == 42

def test_result_unwrap(monkeypatch):
    env = run("import result\nr = result.ok(99)\nv = result.unwrap(r)", monkeypatch)
    assert env["v"] == 99

def test_result_unwrap_or(monkeypatch):
    env = run("import result\nr = result.err(\"fail\")\nv = result.unwrap_or(r, 0)", monkeypatch)
    assert env["v"] == 0

def test_option_some(monkeypatch):
    env = run("import option\no = option.some(7)\nt = option.is_some(o)\nv = option.get(o)", monkeypatch)
    assert env["t"] is True and env["v"] == 7

def test_option_none(monkeypatch):
    env = run("import option\no = option.none()\nt = option.is_none(o)\nv = option.get(o, -1)", monkeypatch)
    assert env["t"] is True and env["v"] == -1

def test_option_map(monkeypatch):
    env = run("""import option
def double(x):
    return x * 2
o = option.some(5)
m = option.map(o, double)
v = option.get(m)
""", monkeypatch)
    assert env["v"] == 10

def test_option_unwrap_or_else(monkeypatch):
    env = run("""import option
def fallback():
    return 42
o = option.none()
v = option.unwrap_or_else(o, fallback)
""", monkeypatch)
    assert env["v"] == 42
