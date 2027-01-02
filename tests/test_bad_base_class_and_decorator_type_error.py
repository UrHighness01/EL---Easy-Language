"""Regression test: a non-class base (`class C(5):`) and a non-callable
decorator (`@5`) both raised an untagged, uncatchable RuntimeErrorEL
instead of a catchable TypeError - real Python raises TypeError for
both ("int expected at most 2 arguments..." and "'int' object is not
callable" respectively), and either can legitimately happen at runtime
when the base/decorator is itself a variable rather than a literal.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_non_class_base_raises_catchable_type_error():
    env = run("""
try:
    x = 5
    class C(x):
        pass
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_non_callable_decorator_raises_catchable_type_error():
    env = run("""
try:
    d = 5
    @d
    def f(): pass
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_instance_decorator_without_call_raises_type_error_with_message():
    env = run("""
try:
    class NoCall: pass
    @NoCall()
    def f(): pass
    r = "no error"
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "'NoCall' object is not callable"


def test_valid_base_class_and_decorator_still_work():
    env = run("""
class Base: pass
class C(Base): pass

def deco(fn):
    return fn

@deco
def f():
    return 5

r = [C().__class__.__name__, f()]
""")
    assert env["r"] == ["C", 5]
