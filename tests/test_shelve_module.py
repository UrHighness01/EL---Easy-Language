"""Regression test: shelve module had no implementation at all."""
from __future__ import annotations
import os
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_shelve_persists_values(monkeypatch):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "test.db")
        env = run(f"""
import shelve
sh = shelve.open({path!r})
sh["a"] = 1
sh["b"] = [1, 2, 3]
sh.close()

sh2 = shelve.open({path!r})
r1 = sh2["a"]
r2 = sh2["b"]
sh2.close()
""", monkeypatch)
        assert env["r1"] == 1
        assert env["r2"] == [1, 2, 3]
