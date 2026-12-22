"""Tests for a bare (unparenthesized) comma-separated right-hand side in
assignment, e.g. "a, b = b, a" (the classic swap idiom) or "x = 1, 2".

Previously only a *parenthesized* tuple worked on the right of "=" --
"x = (1, 2)" was fine but the bare form "x = 1, 2" raised "Unexpected
token COMMA", and a bare-tuple left-hand side like "a, b = b, a" failed
for the same reason on its right-hand side.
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


def test_classic_swap_idiom():
    interp = run("a = 1\nb = 2\na, b = b, a\n")
    assert interp.env.get('a') == 2
    assert interp.env.get('b') == 1


def test_bare_tuple_assignment_to_plain_variable():
    interp = run("x = 1, 2\n")
    assert interp.env.get('x') == (1, 2)


def test_bare_tuple_destructure_declaration():
    interp = run("a, b = 1, 2\n")
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 2


def test_three_way_swap():
    interp = run("a, b, c = 1, 2, 3\na, b, c = c, a, b\n")
    assert interp.env.get('a') == 3
    assert interp.env.get('b') == 1
    assert interp.env.get('c') == 2


def test_bare_tuple_rhs_on_attribute_target():
    interp = run("""
class X:
    def __init__():
        self.p = null

x = X()
x.p = 1, 2
r = x.p
""")
    assert interp.env.get('r') == (1, 2)


def test_bare_tuple_rhs_on_index_target():
    interp = run('d = {}\nd["k"] = 1, 2\n')
    assert interp.env.get('d') == {"k": (1, 2)}


def test_single_element_trailing_comma_is_still_a_one_tuple():
    # Not a swap/multi-assign case, but a related edge: a single bare
    # trailing comma must still produce a 1-tuple, not just unwrap to
    # the bare value.
    interp = run("x = 1,\n")
    assert interp.env.get('x') == (1,)


def test_parenthesized_tuple_rhs_still_works_unchanged():
    interp = run("x = (1, 2)\n")
    assert interp.env.get('x') == (1, 2)


def test_bare_tuple_return_multiple_values():
    # "return a, b" is the common Python idiom for returning multiple
    # values -- previously failed the same way assignment's RHS did.
    interp = run("""
def f():
    return 1, 2

a, b = f()
""")
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 2


def test_bare_tuple_return_as_single_tuple_value():
    interp = run("""
def f():
    return 1, 2

r = f()
""")
    assert interp.env.get('r') == (1, 2)
