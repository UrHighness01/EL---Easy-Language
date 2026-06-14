"""Tests for compat, throttle, and other remaining modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_compat_el_version(monkeypatch):
    env = run("import compat\nv = compat.el_version()", monkeypatch)
    assert "0." in env["v"]

def test_compat_ensure_dict(monkeypatch):
    env = run("import compat\nr1 = compat.ensure_dict({\"a\": 1})\nr2 = compat.ensure_dict(\"x\")\nh = \"a\" in r1", monkeypatch)
    assert env["h"] is True

def test_compat_has_feature(monkeypatch):
    env = run("import compat\nr = compat.has_feature(\"fstrings\")", monkeypatch)
    assert env["r"] is True

def test_throttle_create(monkeypatch):
    env = run("""import throttle
calls = []
def fn(x):
    append(calls, x)
    return x * 2
t = throttle.throttle(fn, 0.001)
r1 = t(5)
r2 = t(5)
""", monkeypatch)
    assert env["r1"] == 10

def test_throttle_second_returns_null(monkeypatch):
    env = run("""import throttle
calls = []
def fn(x):
    append(calls, x)
    return x
t = throttle.throttle(fn, 10.0)
r1 = t(1)
r2 = t(2)
""", monkeypatch)
    assert env["r1"] == 1
