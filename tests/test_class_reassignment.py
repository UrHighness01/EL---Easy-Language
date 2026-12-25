"""Regression test: assigning instance.__class__ stored a plain field
named '__class__' instead of actually changing the instance's class
(Python's dynamic class-switching feature) - method lookup, type(),
and isinstance() all stayed on the original class.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_class_reassignment_changes_instance_class():
    interp = run("""
class A:
    def hi():
        return "A"
class B:
    def hi():
        return "B"

a = A()
r1 = a.hi()
a.__class__ = B
r2 = a.hi()
r3 = type(a).__name__
r4 = isinstance(a, B)
r5 = isinstance(a, A)
""")
    assert interp.env.get('r1') == "A"
    assert interp.env.get('r2') == "B"
    assert interp.env.get('r3') == "B"
    assert interp.env.get('r4') is True
    assert interp.env.get('r5') is False


def test_class_reassignment_rejects_non_class():
    interp = run("""
class A:
    pass
a = A()
caught = false
try:
    a.__class__ = 5
except TypeError:
    caught = true
""")
    assert interp.env.get('caught') is True
