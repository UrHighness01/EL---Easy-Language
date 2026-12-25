"""Regression tests:
- `for x in 5:` raised an untagged, uncatchable RuntimeErrorEL
  ("Object is not iterable in for-loop") instead of a catchable
  TypeError matching real Python's "'int' object is not iterable".
- `~"abc"` raised an untagged, uncatchable RuntimeErrorEL
  ("unsupported operand type for ~: 'str'") instead of a catchable
  TypeError matching real Python's "bad operand type for unary ~: 'str'".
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


def test_for_loop_over_int_raises_catchable_type_error():
    interp = run_code("""
caught = null
try:
    for x in 5:
        pass
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "'int' object is not iterable"


def test_invert_str_raises_catchable_type_error():
    interp = run_code("""
caught = null
try:
    ~"abc"
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "bad operand type for unary ~: 'str'"
