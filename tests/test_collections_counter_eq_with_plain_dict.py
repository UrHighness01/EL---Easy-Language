"""Regression test: pure_stdlib collections.Counter.__eq__ crashed
(AttributeError: 'data' not found) when compared against a plain dict
(or anything else that isn't also a Counter). Real Python's Counter IS
a dict subclass, so Counter == Counter and Counter == a plain dict both
compare by content - unlike deque/OrderedDict's crash-or-False behavior
against a different type.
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


def test_counter_eq_plain_dict_compares_by_content(monkeypatch):
    env = run("""
import collections
c = collections.Counter(a=1, b=2)
vs_dict = c == {"a": 1, "b": 2}
reflected = {"a": 1, "b": 2} == c
not_equal_dict = c == {"a": 1}
vs_other_counter = c == collections.Counter(a=1, b=2)
vs_different_counter = c == collections.Counter(a=1)
vs_unrelated = c == 5
""", monkeypatch)
    assert env["vs_dict"] is True
    assert env["reflected"] is True
    assert env["not_equal_dict"] is False
    assert env["vs_other_counter"] is True
    assert env["vs_different_counter"] is False
    assert env["vs_unrelated"] is False
