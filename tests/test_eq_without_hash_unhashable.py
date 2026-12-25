"""Regression test: a class defining __eq__ but not __hash__ stayed
hashable in EL (falling back to a default identity hash), unlike real
Python's rule that __hash__ is implicitly set to None in that case -
`{instance}` should raise TypeError("unhashable type: '<ClassName>'"),
not silently succeed.

On Python 3.12+, CPython's own dict/set-literal construction also
wraps that TypeError with "cannot use '<type>' as a set element/dict
key (...)" (older versions raise the bare "unhashable type: ..."); the
wrapped type was the internal ELInstance's own Python-level qualified
name ('el.interpreter.ELInstance') rather than the EL class name real
Python would show. Only the inner "unhashable type: 'Point'" portion
is asserted here, since the outer wrapper is version-dependent.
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


def test_eq_without_hash_makes_class_unhashable():
    interp = run_code("""
class Point:
    def __init__(x, y):
        self.x, self.y = x, y
    def __eq__(other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)

p1 = Point(1, 2)
caught = null
try:
    {p1}
except TypeError as e:
    caught = str(e)
""")
    assert "unhashable type: 'Point'" in interp.env.values["caught"]
    assert "el.interpreter.ELInstance" not in interp.env.values["caught"]


def test_eq_without_hash_unhashable_as_dict_key():
    interp = run_code("""
class Point:
    def __init__(x, y):
        self.x, self.y = x, y
    def __eq__(other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)

p1 = Point(1, 2)
caught = null
try:
    {p1: "a"}
except TypeError as e:
    caught = str(e)
""")
    assert "unhashable type: 'Point'" in interp.env.values["caught"]
    assert "el.interpreter.ELInstance" not in interp.env.values["caught"]


def test_class_with_own_hash_and_eq_stays_hashable():
    interp = run_code("""
class Point:
    def __init__(x, y):
        self.x, self.y = x, y
    def __eq__(other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)
    def __hash__():
        return hash((self.x, self.y))

count = len({Point(1, 2), Point(1, 2), Point(3, 4)})
""")
    assert interp.env.values["count"] == 2
