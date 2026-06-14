"""Tests for ratelimit and profiler modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_ratelimit_allow(monkeypatch):
    env = run("import ratelimit\nr = ratelimit.create(5, 60)\na1 = r.allow()\na2 = r.allow()", monkeypatch)
    assert env["a1"] is True and env["a2"] is True

def test_ratelimit_remaining(monkeypatch):
    env = run("import ratelimit\nr = ratelimit.create(3, 60)\nr.allow()\nr.allow()\nm = r.remaining()", monkeypatch)
    assert env["m"] == 1

def test_ratelimit_reset(monkeypatch):
    env = run("import ratelimit\nr = ratelimit.create(2, 60)\nr.allow()\nr.reset()\nm = r.remaining()", monkeypatch)
    assert env["m"] == 2

def test_profiler_mark(monkeypatch):
    env = run("import profiler\np = profiler.create()\np.mark(\"start\")\nh = p.has(\"start\")", monkeypatch)
    assert env["h"] is True

def test_profiler_elapsed(monkeypatch):
    env = run("import profiler\np = profiler.create()\np.mark(\"t\")\ne = p.elapsed(\"t\")\nr = e >= 0", monkeypatch)
    assert env["r"] is True

def test_profiler_reset(monkeypatch):
    env = run("import profiler\np = profiler.create()\np.mark(\"x\")\np.reset()\nh = p.has(\"x\")", monkeypatch)
    assert env["h"] is False

def test_profiler_summary(monkeypatch):
    env = run("import profiler\np = profiler.create()\np.mark(\"a\")\np.mark(\"b\")\ns = p.summary()", monkeypatch)
    assert "Profile" in env["s"]
