"""Regression test: nested replacement fields inside an f-string format
spec (e.g. f"{name:>{width}}") were passed through to Python's `format()`
as a literal string containing '{width}', which raised "Invalid format
specifier" instead of resolving `width` from the enclosing scope first,
as Python does.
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


def test_nested_width_field():
    interp = run_code("""
name = "world"
width = 10
r = f"{name:>{width}}"
""")
    assert interp.env.get("r") == "     world"


def test_nested_precision_field():
    interp = run_code("""
pi = 3.14159265
prec = 2
r = f"{pi:.{prec}f}"
""")
    assert interp.env.get("r") == "3.14"


def test_plain_spec_still_works():
    interp = run_code("""
pi = 3.14159265
r = f"{pi:.2f}"
""")
    assert interp.env.get("r") == "3.14"


def test_nested_field_with_expression():
    interp = run_code("""
n = "x"
w = 3 + 2
r = f"{n:>{w}}"
""")
    assert interp.env.get("r") == "    x"
