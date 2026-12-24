"""Regression tests for '**' precedence/associativity vs unary operators.

Python semantics: '**' binds tighter than a leading unary '-'/'+'/'~' on
its left (so `-2 ** 2 == -4`, not `4`), and '**' itself is right-
associative (so `2 ** 3 ** 2 == 512`, not `64`).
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


def test_unary_minus_binds_looser_than_power():
    interp = run_code("r = -2 ** 2")
    assert interp.env.get("r") == -4


def test_unary_plus_binds_looser_than_power():
    interp = run_code("r = +2 ** 2")
    assert interp.env.get("r") == 4


def test_power_is_right_associative():
    interp = run_code("""
r1 = 2 ** 3 ** 2
r2 = 2 ** 2 ** 3
""")
    assert interp.env.get("r1") == 512
    assert interp.env.get("r2") == 256


def test_power_rhs_can_be_unary():
    interp = run_code("r = 2 ** -1")
    assert interp.env.get("r") == 0.5


def test_unary_minus_power_unary_minus():
    interp = run_code("r = -2 ** -2")
    assert interp.env.get("r") == -0.25


def test_parenthesized_unary_minus_power():
    interp = run_code("r = (-2) ** 2")
    assert interp.env.get("r") == 4
