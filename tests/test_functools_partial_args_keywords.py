"""Regression test for functools.partial() introspection attributes.

Real functools.partial exposes .func/.args/.keywords so callers can
inspect what was frozen in. EL's _ELPartial wrapper only exposed .func,
so accessing p.args or p.keywords raised an attribute error.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_partial_exposes_args_and_keywords(monkeypatch):
    env = run("""
import functools
def add(a, b, c):
    return a + b + c
p = functools.partial(add, 1, c=3)
r = p(2)
a = p.args
k = p.keywords
""", monkeypatch)
    assert env["r"] == 6
    assert tuple(env["a"]) == (1,)
    assert dict(env["k"]) == {"c": 3}
