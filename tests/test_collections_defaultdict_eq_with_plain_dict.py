"""Regression test: pure_stdlib collections.defaultdict.__eq__ crashed
(AttributeError: 'data' not found) when compared against a plain dict
(or anything else that isn't also a defaultdict). Real Python's
defaultdict IS a dict subclass, so defaultdict == defaultdict and
defaultdict == a plain dict both compare by content, and the
default_factory never affects equality.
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


def test_defaultdict_eq_plain_dict_compares_by_content(monkeypatch):
    env = run("""
import collections
d = collections.defaultdict(int)
d["a"] = 1
vs_dict = d == {"a": 1}
reflected = {"a": 1} == d
not_equal_dict = d == {"a": 2}
other = collections.defaultdict(list)
other["a"] = 1
vs_other_factory = d == other
different = collections.defaultdict(int)
different["a"] = 2
vs_different = d == different
vs_unrelated = d == 5
""", monkeypatch)
    assert env["vs_dict"] is True
    assert env["reflected"] is True
    assert env["not_equal_dict"] is False
    assert env["vs_other_factory"] is True
    assert env["vs_different"] is False
    assert env["vs_unrelated"] is False
