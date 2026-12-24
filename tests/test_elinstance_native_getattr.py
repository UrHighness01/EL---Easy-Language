"""Regression test: native Python machinery that uses the plain
getattr() protocol - such as str.format()'s "{0.attr}" field access -
couldn't see an ELInstance's EL-level attributes, since they live in
self.fields/the class MRO and are normally reached via
ELInstance.get_attr() called directly from eval_expr, not through
Python's own attribute-lookup protocol (__getattr__). Fixed by adding
ELInstance.__getattr__ as a fallback bridging to get_attr().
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


def test_str_format_attribute_field():
    interp = run_code("""
class Box:
    def __init__(v):
        self.items = v
b = Box([10, 20, 30])
r = "{0.items}".format(b)
""")
    assert interp.env.get("r") == "[10, 20, 30]"


def test_str_format_attribute_then_index_field():
    interp = run_code("""
class Box:
    def __init__(v):
        self.items = v
b = Box([10, 20, 30])
r = "{0.items[1]}".format(b)
""")
    assert interp.env.get("r") == "20"


def test_normal_attribute_access_still_works():
    interp = run_code("""
class Box:
    def __init__(v):
        self.items = v
b = Box([1, 2, 3])
r = b.items
""")
    assert interp.env.get("r") == [1, 2, 3]


def test_missing_attribute_still_raises():
    interp = run_code("""
class Box:
    def __init__(v):
        self.items = v
caught = false
try:
    x = getattr(Box([1]), "nonexistent")
except Exception as e:
    caught = true
""")
    assert interp.env.get("caught") is True
