"""Tests for pure EL stopwatch module (pure_stdlib/stopwatch.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_stopwatch_create(monkeypatch):
    env = run("import stopwatch\nsw = stopwatch.stopwatch()", monkeypatch)
    assert env["sw"] is not None


def test_stopwatch_start_elapsed(monkeypatch):
    env = run("import stopwatch\nsw = stopwatch.stopwatch()\nsw.start()\ne = sw.elapsed()\nr = e >= 0", monkeypatch)
    assert env["r"] is True


def test_stopwatch_reset(monkeypatch):
    env = run("import stopwatch\nsw = stopwatch.stopwatch()\nsw.start()\nsw.reset()\ne = sw.elapsed()", monkeypatch)
    assert env["e"] == 0


def test_stopwatch_restart(monkeypatch):
    env = run("import stopwatch\nsw = stopwatch.stopwatch()\nsw.restart()\ne = sw.elapsed()\nr = e >= 0", monkeypatch)
    assert env["r"] is True
