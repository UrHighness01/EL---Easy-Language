"""Regression test: repr() on an unraised builtin exception instance
(e.g. ValueError("a")) leaked the internal {'__type__':..., 'value':...,
'args':...} dict representation instead of a Python-style
"ValueError('a')" repr, unlike str() which already handled this shape."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_repr_single_arg():
    env = run("""
v = ValueError("v")
r = repr(v)
""")
    assert env["r"] == "ValueError('v')"


def test_repr_multi_arg():
    env = run("""
e = ValueError("a", "b", 3)
r = repr(e)
""")
    assert env["r"] == "ValueError('a', 'b', 3)"


def test_repr_matches_for_builtin_bound_types_too():
    env = run("""
t = TypeError("t")
r = repr(t)
""")
    assert env["r"] == "TypeError('t')"
