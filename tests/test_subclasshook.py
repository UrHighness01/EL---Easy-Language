"""Regression test: __subclasshook__ (the hook ABCMeta/typing.Protocol use
for duck-typed issubclass()/isinstance() checks) was not dispatched at all -
isinstance()/issubclass() only ever checked actual MRO membership, so a
class relying on __subclasshook__ to recognize structurally-compatible
classes it never explicitly inherited from always returned False.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_subclasshook_duck_typed_issubclass_and_isinstance():
    code = """
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area():
        pass

    @classmethod
    def __subclasshook__(C):
        if cls is Shape:
            if any("area" in B.__dict__ for B in C.__mro__):
                return true
        return NotImplemented

class Square:
    def area():
        return 4

class NotAShape:
    def perimeter():
        return 0

is_sub = issubclass(Square, Shape)
is_not_sub = issubclass(NotAShape, Shape)
is_inst = isinstance(Square(), Shape)
is_not_inst = isinstance(NotAShape(), Shape)
"""
    interp = run_code(code)
    assert interp.env.get('is_sub') is True
    assert interp.env.get('is_not_sub') is False
    assert interp.env.get('is_inst') is True
    assert interp.env.get('is_not_inst') is False


def test_class_without_subclasshook_unaffected():
    code = """
class A:
    pass

class B(A):
    pass

r1 = issubclass(B, A)
r2 = issubclass(A, B)
r3 = isinstance(B(), A)
"""
    interp = run_code(code)
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is False
    assert interp.env.get('r3') is True


def test_subclasshook_sees_real_type_not_name_string():
    # Regression test: isinstance()/issubclass() passed the candidate
    # class to __subclasshook__ as type(obj).__name__ (a bare string)
    # for a non-ELInstance value, instead of the real type object -
    # hasattr(candidate, "__len__") on the string "int" spuriously
    # returned True (plain Python strings have their own __len__),
    # so isinstance(5, Sized) wrongly matched a Sized Protocol.
    code = """
from typing import Protocol, runtime_checkable

@runtime_checkable
class Sized(Protocol):
    @classmethod
    def __subclasshook__(C):
        return hasattr(C, "__len__")

class Box:
    def __len__():
        return 5

is_box_sized = isinstance(Box(), Sized)
is_int_sized = isinstance(5, Sized)
"""
    interp = run_code(code)
    assert interp.env.get('is_box_sized') is True
    assert interp.env.get('is_int_sized') is False
