"""Regression test: `yield a, b` (bare comma-separated implicit tuple,
no parens) raised "Unexpected token COMMA" - yield only ever parsed a
single comparison-level expression, unlike `return a, b` which already
supported the bare-tuple form via `_parse_assignment_rhs()`.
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


def test_yield_bare_tuple(capsys):
    run_code("""
def gen():
    yield 1, 2
    yield 3, 4

print(list(gen()))
""")
    assert capsys.readouterr().out.strip() == "[(1, 2), (3, 4)]"


def test_yield_parenthesized_tuple_still_works(capsys):
    run_code("""
def gen():
    yield (1, 2)

print(list(gen()))
""")
    assert capsys.readouterr().out.strip() == "[(1, 2)]"


def test_yield_single_value_still_works(capsys):
    run_code("""
def gen():
    yield 1
    yield 2

print(list(gen()))
""")
    assert capsys.readouterr().out.strip() == "[1, 2]"


def test_yield_none_still_works(capsys):
    run_code("""
def gen():
    yield

print(list(gen()))
""")
    assert capsys.readouterr().out.strip() == "[None]"
