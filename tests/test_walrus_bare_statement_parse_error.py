"""
Regression test: a bare (unparenthesized) walrus assignment expression
used as a standalone statement must be a clean ParseError, matching
CPython's SyntaxError for `x := True` at statement level. Wrapping it in
parens, `(x := True)`, remains valid.
"""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
from el.parser import ParseError


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bare_walrus_statement_raises_parse_error():
    with pytest.raises(ParseError):
        run("x := true\n")


def test_parenthesized_walrus_statement_is_valid():
    interp = run("(x := true)\nprint(x)\n")
    assert interp.env.get('x') is True


def test_walrus_still_works_in_if_condition():
    interp = run("""
x = 5
if (y := x + 1) > 5:
    result = y
""")
    assert interp.env.get('result') == 6


def test_walrus_still_works_in_comprehension():
    interp = run("""
result = [z := n * 2 for n in range(3)]
""")
    assert interp.env.get('result') == [0, 2, 4]
    assert interp.env.get('z') == 4
