"""property() with no arguments and wrong-arity errors.

CPython's property(fget=None, fset=None, fdel=None, doc=None) accepts zero
arguments (all None) and raises TypeError for more than 4 arguments
("property() takes at most 4 arguments (5 given)"). EL previously raised
RuntimeError("property() takes exactly one argument") for property() and
RuntimeError for >4 args.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_property_no_args():
    env = run("""
p = property()
r = [p.fget, p.fset, p.fdel]
""")
    assert env["r"] == [None, None, None]


def test_property_no_args_as_class_attribute():
    env = run("""
class C:
    x = property()
try:
    C().x
except AttributeError:
    r = "AttributeError"
""")
    assert env["r"] == "AttributeError"


def test_property_too_many_args_raises_type_error():
    env = run("""
try:
    property(1, 2, 3, 4, 5)
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "property() takes at most 4 arguments (5 given)"


def test_property_decorator_still_works():
    env = run("""
class C:
    @property
    def x():
        return 3
r = C().x
""")
    assert env["r"] == 3
