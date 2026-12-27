"""Regression test: uuid.el lacked NIL/MAX constants and getnode()."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_nil_and_max(monkeypatch):
    env = run("""
import uuid
r1 = str(uuid.NIL)
r2 = str(uuid.MAX)
""", monkeypatch)
    assert env["r1"] == "00000000-0000-0000-0000-000000000000"
    assert env["r2"] == "ffffffff-ffff-ffff-ffff-ffffffffffff"


def test_getnode_stable_and_positive(monkeypatch):
    env = run("""
import uuid
n1 = uuid.getnode()
n2 = uuid.getnode()
r = n1 > 0 and n1 == n2
""", monkeypatch)
    assert env["r"] is True
