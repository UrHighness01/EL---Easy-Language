"""Regression test: a subclass of a __slots__ class that does NOT
declare its own __slots__ should get an implicit __dict__ (matching
real Python - any class in the MRO without __slots__ gives the whole
hierarchy a free-form __dict__), but __slots__ restriction was wrongly
still enforced using the union of slots declared anywhere in the MRO,
so even the subclass's own declared attributes (never listed in any
__slots__) failed to set.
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


def test_subclass_without_own_slots_gets_implicit_dict():
    interp = run_code("""
class Base:
    __slots__ = ("a",)
    def __init__(a):
        self.a = a

class SubWithDict(Base):
    def __init__(a, b):
        super().__init__(a)
        self.b = b

sd = SubWithDict(1, 2)
sd.c = 3
result = (sd.a, sd.b, sd.c)
""")
    assert interp.env.values["result"] == (1, 2, 3)


def test_subclass_with_own_slots_still_restricted():
    interp = run_code("""
class Base:
    __slots__ = ("a",)
    def __init__(a):
        self.a = a

class Sub(Base):
    __slots__ = ("b",)
    def __init__(a, b):
        super().__init__(a)
        self.b = b

s = Sub(1, 2)
caught = null
try:
    s.c = 3
except AttributeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "'Sub' object has no attribute 'c' and no __dict__ for setting new attributes"


def test_intermediate_non_slots_ancestor_grants_dict_to_leaf():
    interp = run_code("""
class Base:
    pass

class Mid(Base):
    __slots__ = ("a",)
    def __init__(a):
        self.a = a

m = Mid(1)
m.b = 2
result = (m.a, m.b)
""")
    assert interp.env.values["result"] == (1, 2)
