"""
Regression test: a numeric literal immediately followed by an identifier-start
character with no space (e.g. `1or2`, `5if x`, `0x1for`) is an ambiguous,
invalid token sequence in real Python ("invalid {kind} literal"), not a
number token followed by a separate identifier token.
"""
import pytest

from el.lexer import Lexer, LexError
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


@pytest.mark.parametrize("src", [
    "x = 1or2",
    "x = 1or 2",
    "x = 2in[1, 2]",
    "x = 0x1for",
    "x = 1.0if true else 2",
])
def test_number_followed_by_identifier_raises_lex_error(src):
    with pytest.raises(LexError):
        Lexer(src).lex()


def test_valid_number_expressions_still_work():
    interp = Interpreter()
    toks = Lexer("x = 1 if true else 2\ny = 1.e10\nz = 2 ** 3 ** 2").lex()
    program = Parser(toks).parse()
    interp.exec(program)
    assert interp.env.get('x') == 1
    assert interp.env.get('y') == 1e10
    assert interp.env.get('z') == 512
