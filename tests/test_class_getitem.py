"""Regression test: __class_getitem__ (Python's generic-class subscript
protocol, e.g. `Container[int]`) was not dispatched at all - subscripting
an ELClass fell straight through to native Python subscripting of the
ELClass dataclass object, raising "'ELClass' object is not subscriptable".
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


def test_class_getitem_dispatch():
    interp = run_code("""
class Container:
    def __class_getitem__(item):
        return "Container[" + str(item) + "]"

r1 = Container[int]
r2 = Container[str]
""")
    assert interp.env.get("r1") == "Container[<class 'int'>]"
    assert interp.env.get("r2") == "Container[<class 'str'>]"


def test_class_getitem_can_see_cls():
    interp = run_code("""
class Container:
    def __class_getitem__(item):
        return cls.__name__ + "[" + str(item) + "]"

r = Container[42]
""")
    assert interp.env.get("r") == "Container[42]"


def test_subscripting_class_without_class_getitem_raises():
    interp = Interpreter()
    toks = Lexer("""
class Plain:
    pass

x = Plain[int]
""").lex()
    program = Parser(toks).parse()
    import pytest
    with pytest.raises(Exception):
        interp.exec(program)
