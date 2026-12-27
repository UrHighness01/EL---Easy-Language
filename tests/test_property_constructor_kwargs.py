"""Regression test: property() didn't accept keyword arguments
(fset=/fget=/fdel=/doc=) or multiple positional arguments, matching
real Python's property(fget=None, fset=None, fdel=None, doc=None)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_property_fset_only_keyword():
    env = run("""
class Foo:
    def set_x(v):
        self._x = v
    x = property(fset=set_x)

f = Foo()
f.x = 5
r = f._x
got_error = false
try:
    print(f.x)
except AttributeError:
    got_error = true
""")
    assert env["r"] == 5
    assert env["got_error"] is True


def test_property_positional_fget_fset():
    env = run("""
class Foo:
    def get_x():
        return self._val
    def set_x(v):
        self._val = v
    x = property(get_x, set_x)

f = Foo()
f.x = 10
r = f.x
""")
    assert env["r"] == 10


def test_property_decorator_still_works():
    env = run("""
class Bar:
    @property
    def y():
        return 42

b = Bar()
r = b.y
""")
    assert env["r"] == 42
