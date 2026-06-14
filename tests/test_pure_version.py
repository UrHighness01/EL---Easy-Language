"""Tests for pure EL version module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_parse_simple(monkeypatch):
    env = run("import version\np = version.parse(\"1.2.3\")", monkeypatch)
    assert env["p"] == [1, 2, 3]

def test_compare_gt(monkeypatch):
    env = run("import version\nc = version.compare(\"2.0\", \"1.0\")", monkeypatch)
    assert env["c"] == 1

def test_compare_lt(monkeypatch):
    env = run("import version\nc = version.compare(\"1.0\", \"2.0\")", monkeypatch)
    assert env["c"] == -1

def test_compare_eq(monkeypatch):
    env = run("import version\nc = version.compare(\"1.0\", \"1.0\")", monkeypatch)
    assert env["c"] == 0

def test_gt(monkeypatch):
    env = run("import version\nv = version.gt(\"2.0\", \"1.0\")", monkeypatch)
    assert env["v"] is True

def test_lt(monkeypatch):
    env = run("import version\nv = version.lt(\"1.0\", \"2.0\")", monkeypatch)
    assert env["v"] is True

def test_eq(monkeypatch):
    env = run("import version\nv = version.eq(\"1.0\", \"1.0\")", monkeypatch)
    assert env["v"] is True

def test_gte(monkeypatch):
    env = run("import version\nv1 = version.gte(\"2.0\", \"1.0\")\nv2 = version.gte(\"1.0\", \"1.0\")", monkeypatch)
    assert env["v1"] is True and env["v2"] is True

def test_sort(monkeypatch):
    env = run("import version\ns = version.sort([\"3.0\", \"1.0\", \"2.0\"])", monkeypatch)
    assert env["s"] == ["1.0", "2.0", "3.0"]

def test_max(monkeypatch):
    env = run("import version\nm = version.max([\"1.0\", \"3.0\", \"2.0\"])", monkeypatch)
    assert env["m"] == "3.0"

def test_min(monkeypatch):
    env = run("import version\nm = version.min([\"3.0\", \"1.0\", \"2.0\"])", monkeypatch)
    assert env["m"] == "1.0"

def test_filter(monkeypatch):
    env = run("import version\nf = version.filter([\"1.0\", \"2.0\", \"3.0\"], \"2.0\")", monkeypatch)
    assert len(env["f"]) >= 2
