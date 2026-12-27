from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_star_in_bare_tuple_assignment():
    env = run("""
a = 1, 2, *[3, 4]
""")
    assert env["a"] == (1, 2, 3, 4)


def test_star_in_return_tuple():
    env = run("""
def f():
    return 1, 2, *[3, 4]

r = f()
""")
    assert env["r"] == (1, 2, 3, 4)


def test_star_as_first_tuple_element():
    env = run("""
b = *[1, 2], 3
""")
    assert env["b"] == (1, 2, 3)


def test_plain_bare_tuple_assignment_still_works():
    env = run("""
a = 1, 2
""")
    assert env["a"] == (1, 2)
