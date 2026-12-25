"""Regression test: __import__() was missing entirely."""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def test_dunder_import_loads_a_module():
    code = """
m = __import__("math")
r = m.sqrt(16)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert abs(interp.env.get("r") - 4.0) < 1e-9
