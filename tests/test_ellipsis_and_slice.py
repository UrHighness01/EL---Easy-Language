"""Regression test: the Ellipsis literal (`...`) wasn't lexed at all
(raised "Unexpected token DOT"), and the `slice(...)` builtin used to
construct an explicit slice object for subscripting wasn't registered
("Undefined variable 'slice'").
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


def test_ellipsis_literal():
    interp = run_code("r = ...")
    assert interp.env.get("r") is ...


def test_ellipsis_type_name():
    interp = run_code("r = type(...)")
    assert interp.env.get("r") == "ellipsis"


def test_slice_builtin_two_arg():
    interp = run_code("""
a = [0, 1, 2, 3, 4, 5]
s = slice(1, 4)
r = a[s]
""")
    assert interp.env.get("r") == [1, 2, 3]


def test_slice_builtin_three_arg():
    interp = run_code("""
a = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
s = slice(1, 8, 2)
r = a[s]
""")
    assert interp.env.get("r") == [1, 3, 5, 7]


def test_slice_builtin_one_arg():
    interp = run_code("""
a = [0, 1, 2, 3, 4]
s = slice(3)
r = a[s]
""")
    assert interp.env.get("r") == [0, 1, 2]
