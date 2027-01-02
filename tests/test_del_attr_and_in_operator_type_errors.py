"""Regression test: `del x.foo` on a builtin without __dict__ (e.g. int)
and `x in y` where y doesn't support membership testing both raised an
untagged, uncatchable RuntimeErrorEL with a message that didn't match
real Python's wording, instead of a catchable AttributeError/TypeError.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_del_attr_on_int_raises_attribute_error_with_message():
    env = run("""
try:
    x = 5
    del x.foo
    r = "no error"
except AttributeError as e:
    r = str(e)
""")
    assert env["r"] == "'int' object has no attribute 'foo' and no __dict__ for setting new attributes"


def test_in_operator_on_noncontainer_raises_type_error_with_message():
    # CPython's exact wording for this TypeError varies across versions
    # ("...is not iterable" on some, "...is not a container or
    # iterable" on others) - assert the catchable TypeError and the
    # stable substrings rather than the full exact message.
    env = run("""
try:
    r = 5 in 10
    r = "no error"
except TypeError as e:
    r = str(e)
""")
    assert "int" in env["r"]
    assert "iterable" in env["r"]


def test_del_attr_and_in_operator_still_work_normally():
    env = run("""
class C:
    def __init__():
        self.x = 1
    def __contains__(v):
        return v == 5

c = C()
del c.x
r = [hasattr(c, "x"), 2 in [1, 2, 3], "a" in {"a": 1}, 5 in C()]
""")
    assert env["r"] == [False, True, True, True]
