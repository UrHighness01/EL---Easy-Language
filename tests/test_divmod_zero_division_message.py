"""divmod(x, 0) must raise CPython's own ZeroDivisionError message,
which differs by operand type - EL previously overrode it with a
single hardcoded (and wrong, on both counts) message.
"""
import sys

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_divmod_int_by_zero_message():
    env = run("""
caught = null
try:
    divmod(1, 0)
except ZeroDivisionError as e:
    caught = str(e)
""")
    if sys.version_info >= (3, 14):
        assert env["caught"] == "division by zero"
    else:
        assert env["caught"] == "integer division or modulo by zero"


def test_divmod_float_by_zero_message():
    env = run("""
caught = null
try:
    divmod(1.0, 0)
except ZeroDivisionError as e:
    caught = str(e)
""")
    if sys.version_info >= (3, 14):
        assert env["caught"] == "division by zero"
    else:
        assert env["caught"] == "float divmod()"
