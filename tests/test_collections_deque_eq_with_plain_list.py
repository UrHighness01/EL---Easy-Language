"""Regression test: pure_stdlib collections.deque.__eq__ crashed
(AttributeError: 'items' not found) when compared against a plain list
(or anything else that isn't also a deque). Real Python's
deque == deque compares contents, but deque == a plain list is always
False - never a crash.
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


def test_deque_eq_plain_list_is_false_not_a_crash(monkeypatch):
    env = run("""
import collections
d = collections.deque([1, 2])
vs_list = d == [1, 2]
reflected = [1, 2] == d
not_equal = d != [1, 2]
vs_other_deque = d == collections.deque([1, 2])
vs_different_deque = d == collections.deque([1, 3])
""", monkeypatch)
    assert env["vs_list"] is False
    assert env["reflected"] is False
    assert env["not_equal"] is True
    assert env["vs_other_deque"] is True
    assert env["vs_different_deque"] is False
