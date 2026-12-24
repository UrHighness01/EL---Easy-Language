"""Regression test: `class Box(Generic[T]):` (a common modern-Python
pattern for a generic class) raised "Expected ')' after base list" at
parse time (subscripted generic base classes weren't parseable at
all), and after fixing that, raised "Base class must be a class" at
class-definition time, since typing.Generic is a plain _GenericAlias
instance in EL (never a real ELClass, as EL doesn't implement actual
generics) and so couldn't be used as a base the normal way. Fixed by
discarding the subscript at parse time and, since Generic[T]
contributes no real behavior, treating a resolved-to-Generic base as
if it weren't listed at all, for both the single-base and
multiple-inheritance base-list forms.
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


def test_generic_only_base():
    interp = run_code("""
from typing import TypeVar, Generic
T = TypeVar("T")
class Box(Generic[T]):
    def __init__(v):
        self.v = v
b = Box(5)
r = b.v
""")
    assert interp.env.get("r") == 5


def test_generic_with_multi_typevar():
    interp = run_code("""
from typing import TypeVar, Generic
K = TypeVar("K")
V = TypeVar("V")
class Pair(Generic[K, V]):
    def __init__(k, v):
        self.k = k
        self.v = v
p = Pair(1, 2)
r = (p.k, p.v)
""")
    assert interp.env.get("r") == (1, 2)


def test_generic_combined_with_real_base_either_order():
    interp = run_code("""
from typing import TypeVar, Generic
T = TypeVar("T")
class Base:
    def greet():
        return "hi"
class A(Generic[T], Base):
    pass
class B(Base, Generic[T]):
    pass
r_a = A().greet()
r_b = B().greet()
""")
    assert interp.env.get("r_a") == "hi"
    assert interp.env.get("r_b") == "hi"
