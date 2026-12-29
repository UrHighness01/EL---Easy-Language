"""staticmethod/classmethod descriptor semantics matching CPython.

- staticmethod(f) is callable (Python 3.10+): staticmethod(f)(*args)
  calls f(*args). EL previously returned another StaticMethodDescriptor.
- classmethod objects are NOT callable: classmethod(f)() raises
  TypeError("'classmethod' object is not callable").
- Arity errors are TypeError with CPython's messages:
  "staticmethod expected 1 argument, got N" / "classmethod expected 1
  argument, got N" (was RuntimeError).
- @staticmethod / @classmethod decorator usage still works.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_staticmethod_object_is_callable():
    env = run("""
def f(a): return a * 2
s = staticmethod(f)
r = s(5)
""")
    assert env["r"] == 10


def test_staticmethod_object_callable_with_el_method():
    env = run("""
class C:
    def f(a): return a + 1
s = staticmethod(C.f)
r = s(4)
""")
    assert env["r"] == 5


def test_staticmethod_decorator_still_works():
    env = run("""
class C:
    @staticmethod
    def f(): return 1
r = [C.f(), C().f()]
""")
    assert env["r"] == [1, 1]


def test_classmethod_object_not_callable():
    env = run("""
def f(): return 1
c = classmethod(f)
try:
    c()
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "'classmethod' object is not callable"


def test_classmethod_decorator_still_works():
    env = run("""
class C:
    @classmethod
    def f(): return cls.__name__
r = [C.f(), C().f()]
""")
    assert env["r"] == ["C", "C"]


def test_staticmethod_classmethod_arity_errors():
    env = run("""
def f(): pass
a = "none"
try:
    staticmethod()
except TypeError as e:
    a = str(e)
b = "none"
try:
    staticmethod(f, f)
except TypeError as e:
    b = str(e)
c = "none"
try:
    classmethod()
except TypeError as e:
    c = str(e)
r = [a, b, c]
""")
    assert env["r"] == [
        "staticmethod expected 1 argument, got 0",
        "staticmethod expected 1 argument, got 2",
        "classmethod expected 1 argument, got 0",
    ]
