"""Regression test: imaginary-number literals (e.g. `4j`, `3.14j`) were not
lexed at all - the lexer stopped at the digits and left the trailing 'j' to
be re-lexed as an identifier, causing 'Undefined variable' errors for any
expression using complex-number syntax.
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


def test_imaginary_literal_basic():
    interp = run_code("r = 4j")
    assert interp.env.get("r") == complex(0, 4)


def test_complex_arithmetic():
    interp = run_code("z = 3 + 4j")
    assert interp.env.get("z") == complex(3, 4)


def test_complex_attrs_and_abs():
    interp = run_code("""
z = 3 + 4j
re = z.real
im = z.imag
mag = abs(z)
""")
    assert interp.env.get("re") == 3.0
    assert interp.env.get("im") == 4.0
    assert interp.env.get("mag") == 5.0


def test_complex_multiplication_and_power():
    interp = run_code("""
w = 1j * 1j
p = 2j ** 2
""")
    assert interp.env.get("w") == complex(-1, 0)
    assert interp.env.get("p") == complex(-4, 0)


def test_float_imaginary_literal():
    interp = run_code("r = 3.14j")
    assert interp.env.get("r") == complex(0, 3.14)
