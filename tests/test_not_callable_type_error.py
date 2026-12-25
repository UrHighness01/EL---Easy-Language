"""Regression test: calling a non-callable value (e.g. `x()` where x
is an int) raised an untagged, uncatchable RuntimeErrorEL ("Attempted
to call non-function") instead of a catchable TypeError matching real
Python's "'<type>' object is not callable".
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


def test_calling_an_int_raises_catchable_type_error():
    interp = run_code("""
x = 1
caught = null
try:
    x()
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "'int' object is not callable"


def test_calling_a_list_raises_catchable_type_error():
    interp = run_code("""
x = [1, 2]
caught = null
try:
    x()
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "'list' object is not callable"
