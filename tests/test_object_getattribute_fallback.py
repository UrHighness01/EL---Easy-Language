"""Regression test: object.__getattribute__(self, name) - the standard
way a custom __getattribute__() override falls back to default
attribute lookup - only ever checked plain instance fields, never the
class's own methods or properties via the normal MRO/descriptor
resolution real Python's object.__getattribute__ performs.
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


def test_object_getattribute_falls_back_to_class_method():
    interp = run_code("""
class Base:
    def helper():
        return "helper"

class Logged(Base):
    def __getattribute__(name):
        return object.__getattribute__(self, name)

l = Logged()
result = l.helper()
""")
    assert interp.env.values["result"] == "helper"


def test_object_getattribute_resolves_property():
    interp = run_code("""
class Base:
    @property
    def prop():
        return "prop_val"

class Logged(Base):
    def __getattribute__(name):
        return object.__getattribute__(self, name)

l = Logged()
result = l.prop
""")
    assert interp.env.values["result"] == "prop_val"


def test_object_getattribute_still_resolves_instance_fields():
    interp = run_code("""
class Base:
    def __init__(x):
        self.x = x

class Logged(Base):
    def __getattribute__(name):
        return object.__getattribute__(self, name)

l = Logged(42)
result = l.x
""")
    assert interp.env.values["result"] == 42
