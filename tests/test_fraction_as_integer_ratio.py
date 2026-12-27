"""Regression test: Fraction.as_integer_ratio() ("Attribute
'as_integer_ratio' not found") wasn't implemented in the pure-EL
fractions.Fraction, despite real Python's Fraction supporting it (it
just exposes the already-normalized numerator/denominator as a tuple).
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


def test_as_integer_ratio(capsys):
    code = """
from fractions import Fraction

f = Fraction(6, 8)
print(f.as_integer_ratio())

g = Fraction(-6, 8)
print(g.as_integer_ratio())

h = Fraction(5, 1)
print(h.as_integer_ratio())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["(3, 4)", "(-3, 4)", "(5, 1)"]
