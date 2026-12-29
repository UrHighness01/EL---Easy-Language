"""`C[int]` with a @classmethod-decorated __class_getitem__ must work.

EL's class-subscript dispatch found the raw class attribute and, for a
ClassMethodDescriptor, hit the generic `callable(fn)` branch calling
`fn(idx)` - which is the descriptor's EL constructor convention
`__call__(interp, args)` and crashed with
"ClassMethodDescriptor.__call__() missing 1 required positional argument:
'args'". Unwrap the descriptor's function so the implicit-cls binding
applies (EL methods get cls implicitly, with or without @classmethod).
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_class_getitem_classmethod_basic():
    env = run("""
class C:
    @classmethod
    def __class_getitem__(item):
        return ("cm", cls.__name__, item.__name__)
r = C[int]
""")
    assert env["r"] == ("cm", "C", "int")


def test_class_getitem_classmethod_inherited():
    env = run("""
class A:
    @classmethod
    def __class_getitem__(item):
        return ("A-cm", item.__name__)
class B(A):
    pass
r = B[str]
""")
    assert env["r"] == ("A-cm", "str")


def test_class_getitem_plain_still_works():
    env = run("""
class C:
    def __class_getitem__(item):
        return ("plain", item.__name__)
r = C[int]
""")
    assert env["r"] == ("plain", "int")


def test_class_getitem_classmethod_tuple_index():
    env = run("""
class C:
    @classmethod
    def __class_getitem__(item):
        return [x.__name__ for x in item]
r = C[int, str]
""")
    assert env["r"] == ["int", "str"]
