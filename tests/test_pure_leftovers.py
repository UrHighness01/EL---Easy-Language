"""Tests for remaining modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_intervals_create(monkeypatch):
    env = run("import intervals\ni = intervals.create(1, 10)\ns = i[\"start\"]\ne = i[\"end\"]", monkeypatch)
    assert env["s"] == 1 and env["e"] == 10

def test_intervals_contains(monkeypatch):
    env = run("import intervals\ni = intervals.create(0, 5)\nr1 = intervals.contains(i, 3)\nr2 = intervals.contains(i, 10)", monkeypatch)
    assert env["r1"] is True and env["r2"] is False

def test_intervals_intersect(monkeypatch):
    env = run("""import intervals
a = intervals.create(0, 10)
b = intervals.create(5, 15)
i = intervals.intersect(a, b)
s = i["start"]
e = i["end"]
""", monkeypatch)
    assert env["s"] == 5 and env["e"] == 10

def test_intervals_length(monkeypatch):
    env = run("import intervals\ni = intervals.create(5, 15)\nr = intervals.length(i)", monkeypatch)
    assert abs(env["r"] - 10) < 0.001
