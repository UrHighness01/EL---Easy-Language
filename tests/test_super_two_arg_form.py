"""Regression test: the explicit two-arg form super(type, obj_or_type)
wasn't supported at all ("super() takes no arguments in EL") - only the
bare, implicit super() form was.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_super_two_arg_instance_form():
    env = run("""
class A:
    def greet():
        return "A"

class B(A):
    def greet():
        return "B+" + super(B, self).greet()

b = B()
r = b.greet()
""")
    assert env["r"] == "B+A"


def test_super_two_arg_classmethod_form():
    env = run("""
class C:
    @classmethod
    def make():
        return cls()

class D(C):
    @classmethod
    def make():
        return super(D, cls).make()

r = type(D.make()).__name__
""")
    assert env["r"] == "D"


def test_super_two_arg_rejects_unrelated_type():
    env = run("""
class A:
    pass

class B:
    pass

caught = null
try:
    super(B, A())
except TypeError as e:
    caught = str(e)
""")
    caught = env["caught"]
    assert caught
    assert "is not an instance or subtype of type" in caught
