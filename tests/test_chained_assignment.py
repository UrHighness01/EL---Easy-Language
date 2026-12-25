"""Tests for chained assignment: a = b = c = 5

Currently this fails to parse -- the parser doesn't chain Assignment nodes.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_simple_chain():
    interp = run("a = b = c = 5\n")
    assert interp.env.get('a') == 5
    assert interp.env.get('b') == 5
    assert interp.env.get('c') == 5


def test_chain_with_expression():
    interp = run("a = b = 3 + 4\n")
    assert interp.env.get('a') == 7
    assert interp.env.get('b') == 7


def test_chain_reuses_last_value():
    interp = run("x = 10\ny = x = x + 5\n")
    assert interp.env.get('x') == 15
    assert interp.env.get('y') == 15


def test_chain_with_attribute_targets():
    """`self.a = self.b = 5` previously crashed with "Unexpected token
    EQ" - the attribute-assignment branch only ever parsed a single
    expression for the right-hand side and never checked for a
    further chained '=' afterward (unlike the plain-name branch, which
    had its own separate, Var-only chain-detection logic).
    """
    interp = run("""
class Foo:
    def __init__():
        self.a = null
        self.b = null

f = Foo()
f.a = f.b = 5
r = [f.a, f.b]
""")
    assert interp.env.get('r') == [5, 5]


def test_chain_with_subscript_targets():
    interp = run("""
d = {}
d["x"] = d["y"] = 10
r = d
""")
    assert interp.env.get('r') == {"x": 10, "y": 10}


def test_chain_mixing_name_attribute_and_subscript_targets():
    interp = run("""
class Foo:
    def __init__():
        self.a = null

f = Foo()
d = {}
x = f.a = d["k"] = 7
r = [x, f.a, d["k"]]
""")
    assert interp.env.get('r') == [7, 7, 7]


def test_chain_assigns_left_to_right_preserving_dict_insertion_order():
    """A naive desugaring that assigns the rightmost target first (to
    cache the RHS value, then has earlier targets read back from it)
    is invisible for plain names, but reverses the *visible* insertion
    order for a target with a real side effect - e.g. inserting "y"
    into a dict before "x", instead of Python's actual left-to-right
    evaluation order.
    """
    interp = run("""
d = {}
d["x"] = d["y"] = 1
r = list(d.keys())
""")
    assert interp.env.get('r') == ["x", "y"]


def test_chain_evaluates_rhs_exactly_once():
    interp = run("""
calls = []
def f():
    calls.append(1)
    return 5

a = b = f()
r = len(calls)
""")
    assert interp.env.get('r') == 1
    assert interp.env.get('a') == 5
    assert interp.env.get('b') == 5


def test_chain_with_tuple_destructuring_as_first_target():
    """`a, b = c = [1, 2]` - a tuple-destructuring target chained with
    a later plain-name target - previously crashed with "Unexpected
    token EQ": the destructuring-assignment branch (for a TupleLiteral
    target) had no chain detection at all, unlike the other target
    kinds.
    """
    interp = run("""
a, b = c = [1, 2]
r = [a, b, c]
""")
    assert interp.env.get('r') == [1, 2, [1, 2]]
