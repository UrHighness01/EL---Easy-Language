"""Regression test: Fraction.limit_denominator() ("Attribute
'limit_denominator' not found") and the ** operator (Fraction.__pow__,
"unsupported operand type(s) for **") weren't implemented at all,
despite real Python's Fraction supporting both.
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


def test_limit_denominator_and_pow(capsys):
    code = """
from fractions import Fraction

f = Fraction(3, 4)
print(f.limit_denominator(2))
print(f ** 2)
print(f ** -1)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["1", "9/16", "4/3"]
