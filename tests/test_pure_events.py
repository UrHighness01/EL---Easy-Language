"""Tests for events module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_bus_create(monkeypatch):
    env = run("import events\nb = events.bus()", monkeypatch)
    assert env["b"] is not None

def test_on_emit(monkeypatch):
    env = run("""import events
b = events.bus()
results = []
def cb(d):
    append(results, d)
events.on(b, "test", cb)
events.emit(b, "test", 42)
r = results[0]
""", monkeypatch)
    assert env["r"] == 42

def test_off(monkeypatch):
    env = run("""import events
b = events.bus()
results = []
def cb(d):
    append(results, d)
events.on(b, "x", cb)
events.off(b, "x", cb)
events.emit(b, "x", 1)
c = len(results)
""", monkeypatch)
    assert env["c"] == 0

def test_clear(monkeypatch):
    env = run("""import events
b = events.bus()
def cb(d):
    pass
events.on(b, "a", cb)
events.clear(b)
l = events.listeners(b, "a")
c = len(l)
""", monkeypatch)
    assert env["c"] == 0

def test_on_emit_twice(monkeypatch):
    env = run("""import events
b = events.bus()
results = []
def cb(d):
    append(results, d)
events.on(b, "e", cb)
events.emit(b, "e", 7)
events.emit(b, "e", 8)
c = len(results)
""", monkeypatch)
    assert env["c"] == 2
