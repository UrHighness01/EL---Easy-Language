"""Regression test: secrets.SystemRandom() was entirely missing from
el/stdlib/secrets.py's FFI wrapper - only the module-level convenience
functions (token_hex, choice, etc.) were exposed.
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


def test_system_random_randint_in_range():
    code = """
import secrets
r = secrets.SystemRandom()
v = r.randint(0, 10)
in_range = 0 <= v <= 10
"""
    interp = run_code(code)
    assert interp.env.get('in_range') is True


def test_system_random_choice():
    code = """
import secrets
r = secrets.SystemRandom()
v = r.choice([1, 2, 3])
ok = v in [1, 2, 3]
"""
    interp = run_code(code)
    assert interp.env.get('ok') is True
