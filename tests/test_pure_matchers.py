"""Tests for matchers module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_is_str(monkeypatch):
    env = run("import matchers\nr = matchers.is_str(\"hello\")", monkeypatch)
    assert env["r"] is True

def test_is_int(monkeypatch):
    env = run("import matchers\nr = matchers.is_int(42)", monkeypatch)
    assert env["r"] is True

def test_is_list(monkeypatch):
    env = run("import matchers\nr = matchers.is_list([1, 2])", monkeypatch)
    assert env["r"] is True

def test_is_dict(monkeypatch):
    env = run("import matchers\nr = matchers.is_dict({\"a\": 1})", monkeypatch)
    assert env["r"] is True

def test_is_float(monkeypatch):
    env = run("import matchers\nr = matchers.is_float(3.14)", monkeypatch)
    assert env["r"] is True

def test_is_null(monkeypatch):
    env = run("import matchers\nr = matchers.is_null(null)", monkeypatch)
    assert env["r"] is True

def test_is_empty_list(monkeypatch):
    env = run("import matchers\nr = matchers.is_empty([])", monkeypatch)
    assert env["r"] is True

def test_is_not_empty(monkeypatch):
    env = run("import matchers\nr = matchers.is_empty([1])", monkeypatch)
    assert env["r"] is False

def test_is_number(monkeypatch):
    env = run("import matchers\nr = matchers.is_number(3.14)", monkeypatch)
    assert env["r"] is True

def test_is_truthy(monkeypatch):
    env = run("import matchers\nr = matchers.is_truthy(1)", monkeypatch)
    assert env["r"] is True
