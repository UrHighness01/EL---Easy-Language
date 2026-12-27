"""Regression test: marshal module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dumps_loads_roundtrip(monkeypatch):
    env = run("""
import marshal
data = marshal.dumps([1, 2, "three", {"a": 1}])
r = marshal.loads(data)
""", monkeypatch)
    assert env["r"] == [1, 2, "three", {"a": 1}]


def test_version_constant(monkeypatch):
    env = run("""
import marshal
r = marshal.version
""", monkeypatch)
    assert isinstance(env["r"], int) and env["r"] > 0
