"""Regression test: chained comparisons (`a < b < c`) were parsed as a
left-associative Binary tree - `(a < b) < c` - instead of Python's
`(a < b) and (b < c)`. For plain numbers this frequently produced a
wrong answer silently (e.g. `1 < 5 < 2` evaluated as `True < 2`, i.e.
`1 < 2`, giving True instead of the correct False), and for objects
whose comparison dunders don't support comparing against a bool it
crashed outright (`'<' not supported between instances of 'bool' and
'ELInstance'`).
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


def test_chained_less_than_correctness():
    interp = run_code("""
r1 = 1 < 5 < 2
r2 = 1 < 2 < 3
r3 = 5 > 3 > 10
""")
    assert interp.env.get("r1") is False
    assert interp.env.get("r2") is True
    assert interp.env.get("r3") is False


def test_chained_comparison_with_custom_dunder():
    interp = run_code("""
class Comparable:
    def __init__(v):
        self.v = v
    def __lt__(other):
        return self.v < other.v

a, b, c = Comparable(1), Comparable(2), Comparable(3)
r_true = a < b < c
r_false = a < b < a
""")
    assert interp.env.get("r_true") is True
    assert interp.env.get("r_false") is False


def test_chained_comparison_evaluates_middle_operand_once():
    interp = run_code("""
calls = []
def mid():
    calls.append(1)
    return 5

r = 1 < mid() < 10
count = len(calls)
""")
    assert interp.env.get("r") is True
    assert interp.env.get("count") == 1


def test_chained_comparison_short_circuits():
    interp = run_code("""
calls = []
def never():
    calls.append(1)
    return 10

r = 5 < 2 < never()
count = len(calls)
""")
    assert interp.env.get("r") is False
    assert interp.env.get("count") == 0
