"""Regression test: setattr()/delattr() builtins on an object with no
attribute storage (e.g. an int) raised an untagged, uncatchable
RuntimeErrorEL instead of a catchable AttributeError, unlike CPython.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_setattr_on_int_raises_attribute_error():
    env = run("""
try:
    setattr(5, "foo", 1)
    r = "no error"
except AttributeError as e:
    r = str(e)
""")
    assert "int" in env["r"]
    assert "foo" in env["r"]


def test_delattr_on_int_raises_attribute_error():
    env = run("""
try:
    delattr(5, "foo")
    r = "no error"
except AttributeError as e:
    r = str(e)
""")
    assert "int" in env["r"]
    assert "foo" in env["r"]


def test_delattr_on_missing_instance_field_raises_attribute_error():
    env = run("""
class Foo:
    pass

try:
    f = Foo()
    delattr(f, "bar")
    r = "no error"
except AttributeError as e:
    r = str(e)
""")
    assert "bar" in env["r"]
