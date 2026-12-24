"""Regression test: set intersection/symmetric-difference via '&' and '^'
were hard-restricted to int operands only, raising "unsupported operand
type(s)" for `{1,2,3} & {2,3,4}` and `{1,2,3} ^ {2,3,4}` even though
Python sets support both. '|' and '-' already worked via a generic
fallback; '&' and '^' now get the same fallback.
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


def test_set_intersection():
    interp = run_code("r = {1, 2, 3} & {2, 3, 4}")
    assert interp.env.get("r") == {2, 3}


def test_set_symmetric_difference():
    interp = run_code("r = {1, 2, 3} ^ {2, 3, 4}")
    assert interp.env.get("r") == {1, 4}


def test_set_union_and_difference_still_work():
    interp = run_code("""
u = {1, 2, 3} | {2, 3, 4}
d = {1, 2, 3} - {2, 3, 4}
""")
    assert interp.env.get("u") == {1, 2, 3, 4}
    assert interp.env.get("d") == {1}


def test_int_bitwise_and_xor_still_work():
    interp = run_code("""
a = 6 & 3
b = 6 ^ 3
""")
    assert interp.env.get("a") == 2
    assert interp.env.get("b") == 5


def test_invalid_and_still_raises():
    import pytest
    with pytest.raises(Exception):
        run_code("r = 1 & 'x'")
