"""Regression test: pprint.pformat()/pprint() on a dict with mutually
incomparable key types (e.g. mixing str and int) must not crash - real
Python's pprint tries to sort dict keys but silently falls back to
insertion order when sort() raises TypeError, matching
`python3 -c "import pprint; pprint.pprint({1: 'a', 'b': 2})"` ->
`{1: 'a', 'b': 2}`.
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


def test_pformat_mixed_type_keys_does_not_raise(monkeypatch):
    env = run("""
import pprint
r = pprint.pformat({1: "a", "b": 2})
""", monkeypatch)
    assert env["r"] == "{1: 'a', 'b': 2}"


def test_pformat_mixed_type_keys_multiline_does_not_raise(monkeypatch):
    env = run("""
import pprint
r = pprint.pformat({1: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "b": 2}, width=10)
""", monkeypatch)
    assert "1: 'a" in env["r"]
    assert "'b': 2" in env["r"]
