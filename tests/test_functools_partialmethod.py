"""Regression test: functools.partialmethod() ("Attribute
'partialmethod' not found") wasn't implemented at all, despite real
Python's functools module exposing it as the common way to bind an
instance (as the method's own first positional arg) plus extra fixed
arguments to a method defined elsewhere in the same class.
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


def test_partialmethod_binds_instance_and_fixed_args(capsys):
    code = """
import functools

class Multiplier:
    def multiply(self, factor, x):
        return x * factor
    double = functools.partialmethod(multiply, 2)
    triple = functools.partialmethod(multiply, 3)

m = Multiplier()
print(m.double(5))
print(m.triple(5))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["10", "15"]
