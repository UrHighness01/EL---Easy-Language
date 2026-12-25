"""Regression test: assigning to an index of an immutable sequence
(tuple/str) raised an untagged RuntimeErrorEL ("Cannot assign to index
on type tuple"), not catchable via `except TypeError:` the way real
Python's "'tuple' object does not support item assignment" is.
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


def test_tuple_item_assignment_raises_catchable_type_error():
    interp = run_code("""
t = (1, 2, 3)
caught = null
try:
    t[0] = 5
except TypeError as e:
    caught = e
""")
    assert str(interp.env.values["caught"]) == "'tuple' object does not support item assignment"


def test_string_item_assignment_raises_catchable_type_error():
    interp = run_code("""
s = "abc"
caught = null
try:
    s[0] = "x"
except TypeError as e:
    caught = e
""")
    assert str(interp.env.values["caught"]) == "'str' object does not support item assignment"
