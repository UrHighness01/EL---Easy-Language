"""Regression test: `x[0] = 1` on a non-container (int, float, ...) with
no __setitem__ raised an untagged, uncatchable RuntimeErrorEL with a
message that didn't match real Python's wording, instead of a catchable
TypeError - real Python raises "'int' object does not support item
assignment", the same message EL's own tuple/str/frozenset/bytes
item-assignment rejection a few lines above already used.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_index_assign_on_int_raises_type_error_with_message():
    env = run("""
try:
    x = 5
    x[0] = 1
    r = "no error"
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "'int' object does not support item assignment"


def test_index_assign_on_valid_targets_still_works():
    env = run("""
xs = [1, 2, 3]
xs[0] = 9
d = {"a": 1}
d["b"] = 2

class C:
    def __setitem__(k, v):
        self._data = (k, v)
c = C()
c["x"] = 1

r = [xs, d, c._data]
""")
    assert env["r"] == [[9, 2, 3], {"a": 1, "b": 2}, ("x", 1)]
