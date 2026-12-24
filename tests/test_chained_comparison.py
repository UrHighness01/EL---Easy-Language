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


def test_chained_equality_with_custom_dunder():
    # Regression: equality()'s own chaining for ==/!=/in/is suffered
    # the identical left-associative bug comparison() had for </<=/>/>=
    # - `a == b == c` was parsed as `(a == b) == c`, comparing the
    # previous comparison's bool result against c instead of comparing
    # b and c directly.
    interp = run_code("""
class Weird:
    def __init__(v):
        self.v = v
    def __eq__(other):
        if isinstance(other, Weird):
            return self.v == other.v
        return false

a, b, c = Weird(1), Weird(1), Weird(1)
r_true = a == b == c
r_false_1 = a == b == Weird(2)
r_false_2 = Weird(2) == a == b
""")
    assert interp.env.get("r_true") is True
    assert interp.env.get("r_false_1") is False
    assert interp.env.get("r_false_2") is False


def test_chained_is_and_is_not():
    interp = run_code("""
x = 1
y = 1
z = 2
r1 = x is y is not z
r2 = x is y is z
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is False


def test_chained_not_in():
    interp = run_code("""
r1 = 5 not in [1, 2, 3] not in [[1, 2, 3]]
r2 = 1 not in [1, 2, 3] not in [[4, 5]]
""")
    assert interp.env.get("r1") is False
    assert interp.env.get("r2") is False


def test_parenthesized_comparison_not_flattened_into_outer_chain():
    # A deliberately parenthesized sub-comparison must stay one opaque
    # boolean operand for an enclosing chain, not get spliced into it -
    # `(1 in [1, 2, 3]) is true` compares the *boolean result* of the
    # parenthesized membership test against `true`, it does not chain
    # `1`, `[1, 2, 3]` and `true` together as three linked operands.
    interp = run_code("""
r = (1 in [1, 2, 3]) is true
""")
    assert interp.env.get("r") is True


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


def test_mixed_relational_and_equality_chain():
    """`1 < 2 == 2` previously evaluated as `(1 < 2) == 2` (False, since
    < and ==/!=/in/is were parsed as two separate, unmerged chain
    tiers), instead of Python's `1 < 2 and 2 == 2` (True).
    """
    interp = run_code("""
r1 = 1 < 2 == 2
r2 = (1 < 2) == 2
r3 = 3 == 3 != 4
r4 = 1 < 2 < 3 != 4
r5 = 5 > 3 > 1 == 1
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is False
    assert interp.env.get("r3") is True
    assert interp.env.get("r4") is True
    assert interp.env.get("r5") is True


def test_bare_not_binds_looser_than_in_and_comparisons():
    """`not 1 in [2, 3]` previously parsed as `(not 1) in [2, 3]`
    (False) instead of Python's `not (1 in [2, 3])` (True) - a bare
    `not` not immediately followed by `in` only consumed a single
    bitwise_or() term as its operand, not the rest of the comparison
    chain.
    """
    interp = run_code("""
r1 = not 1 in [2, 3]
r2 = not 1 == 2
r3 = not 1 < 2
r4 = not 5 in [1, 2, 3] or 1 in [1, 2, 3]
r5 = not not true
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is True
    assert interp.env.get("r3") is False
    assert interp.env.get("r4") is True
    assert interp.env.get("r5") is True
