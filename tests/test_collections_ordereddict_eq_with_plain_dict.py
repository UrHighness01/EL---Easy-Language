"""Regression test: pure_stdlib collections.OrderedDict.__eq__ crashed
(AttributeError: 'data' not found) when compared against a plain dict
instead of another OrderedDict. Real Python's OrderedDict == OrderedDict
is order-sensitive, but OrderedDict == a plain dict falls back to dict's
own order-insensitive equality.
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


def test_ordereddict_eq_plain_dict_is_order_insensitive(monkeypatch):
    env = run("""
import collections
a = collections.OrderedDict([("a", 1), ("b", 2)])
same_order = a == {"a": 1, "b": 2}
diff_order = a == {"b": 2, "a": 1}
reflected = {"b": 2, "a": 1} == a
""", monkeypatch)
    assert env["same_order"] is True
    assert env["diff_order"] is True
    assert env["reflected"] is True


def test_ordereddict_eq_ordereddict_is_order_sensitive(monkeypatch):
    env = run("""
import collections
a = collections.OrderedDict([("a", 1), ("b", 2)])
b = collections.OrderedDict([("b", 2), ("a", 1)])
c = collections.OrderedDict([("a", 1), ("b", 2)])
diff_order_eq = a == b
same_order_eq = a == c
""", monkeypatch)
    assert env["diff_order_eq"] is False
    assert env["same_order_eq"] is True
