"""Regression test: lambda parameters with default values
(`lambda x, y=10: x + y`) failed to parse with "Expected ':' after
lambda parameters", since lambda_expr() never looked for a '=' after a
parameter name the way function defs already do.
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


def test_lambda_default_used():
    interp = run_code("""
f = lambda x, y=10: x + y
r = f(5)
""")
    assert interp.env.get("r") == 15


def test_lambda_default_overridden():
    interp = run_code("""
f = lambda x, y=10: x + y
r = f(5, 20)
""")
    assert interp.env.get("r") == 25


def test_lambda_multiple_defaults():
    interp = run_code("""
f = lambda a, b=1, c=2: a + b + c
r1 = f(10)
r2 = f(10, 20)
r3 = f(10, 20, 30)
""")
    assert interp.env.get("r1") == 13
    assert interp.env.get("r2") == 32
    assert interp.env.get("r3") == 60


def test_lambda_without_defaults_still_works():
    interp = run_code("""
f = lambda x, y: x * y
r = f(3, 4)
""")
    assert interp.env.get("r") == 12
