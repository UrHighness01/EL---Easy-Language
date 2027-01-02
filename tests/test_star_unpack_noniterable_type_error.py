"""Regression test: a starred/nested destructuring assignment
(`a, *b = 5`, `(a, b), c = 5, 6`) from a non-iterable value raised an
untagged, uncatchable RuntimeErrorEL with a message that didn't even
match real Python's wording, instead of a catchable TypeError - real
Python raises "cannot unpack non-iterable int object", the same
message EL's own plain (non-starred) unpack already used.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_star_unpack_from_noniterable_raises_type_error():
    env = run("""
try:
    a, *b = 5
    r = "no error"
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "cannot unpack non-iterable int object"


def test_nested_unpack_from_noniterable_raises_type_error():
    env = run("""
try:
    (a, b), c = 5, 6
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_star_unpack_from_valid_iterables_still_works():
    env = run("""
a, *b = [1, 2, 3]
c, *d = "abc"
r = [a, b, c, d]
""")
    assert env["r"] == [1, [2, 3], "a", ["b", "c"]]


def test_nested_unpack_from_valid_iterables_still_works():
    env = run("""
(a, b), c = (1, 2), 3
r = [a, b, c]
""")
    assert env["r"] == [1, 2, 3]
