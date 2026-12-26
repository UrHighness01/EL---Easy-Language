"""Regression test: random.Random (an independent, seedable generator
instance) ("Attribute 'Random' not found") wasn't exported at all,
despite real Python's random module exposing it.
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


def test_random_class_is_seedable_and_reproducible(capsys):
    code = """
import random

r1 = random.Random(42)
r2 = random.Random(42)
print(r1.random() == r2.random())
print(r1.randint(1, 10) in range(1, 11))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True"]
