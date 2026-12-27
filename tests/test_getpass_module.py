"""Regression test: getpass module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_getuser_returns_string(monkeypatch):
    env = run("""
import getpass
r = getpass.getuser()
""", monkeypatch)
    assert isinstance(env["r"], str)
    assert len(env["r"]) > 0


def test_getpass_function_exists(monkeypatch):
    env = run("""
import getpass
r = callable(getpass.getpass)
""", monkeypatch)
    assert env["r"] is True


def test_getpasswarning_exists(monkeypatch):
    env = run("""
import getpass
r = getpass.GetPassWarning
""", monkeypatch)
    assert env["r"] is not None
