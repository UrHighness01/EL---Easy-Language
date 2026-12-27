"""Regression test: the keyword module had no implementation at all
(neither pure nor FFI) - `import keyword` failed outright."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_iskeyword_pure(monkeypatch):
    env = run("""
import keyword
r1 = keyword.iskeyword("if")
r2 = keyword.iskeyword("foo")
""", monkeypatch, True)
    assert env["r1"] is True
    assert env["r2"] is False


def test_iskeyword_ffi(monkeypatch):
    env = run("""
import keyword
r1 = keyword.iskeyword("if")
r2 = keyword.iskeyword("foo")
""", monkeypatch, False)
    assert env["r1"] is True
    assert env["r2"] is False


def test_issoftkeyword_and_kwlist(monkeypatch):
    env = run("""
import keyword
r1 = keyword.issoftkeyword("match")
r2 = len(keyword.kwlist) > 30
""", monkeypatch, True)
    assert env["r1"] is True
    assert env["r2"] is True
