"""Regression test: SomeClass.__new__ should always be reachable as a
class attribute, even when no class in its MRO defines its own
__new__ - real Python falls back to the inherited object.__new__
builtin. Previously this raised a bogus AttributeError, since the
fallback only existed for a bare `super().__new__(cls)` call inside
some other __new__, not for direct attribute access.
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


def test_new_accessible_on_class_with_no_custom_new():
    interp = run_code("""
class WithInit:
    def __init__(x):
        self.x = x

inst = WithInit.__new__(WithInit)
result = type(inst).__name__
has_x_before_init = hasattr(inst, "x")
""")
    assert interp.env.values["result"] == "WithInit"
    assert interp.env.values["has_x_before_init"] is False


def test_new_accessible_on_subclass_with_no_custom_new():
    interp = run_code("""
class Base:
    pass

class Sub(Base):
    def __init__(x):
        self.x = x

inst = Sub.__new__(Sub)
result = type(inst).__name__
""")
    assert interp.env.values["result"] == "Sub"
