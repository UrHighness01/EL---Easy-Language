"""Regression test: accessing a nonexistent attribute/method on a plain
Python-backed builtin value (frozenset, tuple, int, ...) raised an
untagged, uncatchable RuntimeErrorEL ("Left side of '.' must be a
module, class, or instance") instead of a catchable AttributeError
matching real Python's "'<type>' object has no attribute '<name>'".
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


def test_frozenset_missing_method_raises_catchable_attribute_error():
    interp = run_code("""
fs = frozenset([1, 2, 3])
caught = null
try:
    fs.add(4)
except AttributeError as e:
    caught = e
""")
    assert str(interp.env.values["caught"]) == "'frozenset' object has no attribute 'add'"


def test_tuple_missing_attribute_raises_catchable_attribute_error():
    interp = run_code("""
t = (1, 2, 3)
caught = null
try:
    t.append(4)
except AttributeError as e:
    caught = e
""")
    assert str(interp.env.values["caught"]) == "'tuple' object has no attribute 'append'"


def test_int_missing_attribute_raises_catchable_attribute_error():
    interp = run_code("""
n = 5
caught = null
try:
    n.nonexistent
except AttributeError as e:
    caught = e
""")
    assert str(interp.env.values["caught"]) == "'int' object has no attribute 'nonexistent'"
