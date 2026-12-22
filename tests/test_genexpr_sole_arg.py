"""Tests for a bare generator expression as a call's sole argument, e.g.
sum(x for x in y) with no extra wrapping parens.

Previously this required double parens -- sum((x for x in y)) -- since
the call-argument parser only ever recognized a generator expression
inside its own dedicated parenthesized-expression context, never as a
bare argument. Python allows the parens to be dropped specifically when
the generator expression is the call's only argument.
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


def test_sum_bare_genexpr():
    interp = run("x = sum(n * n for n in range(5))\n")
    assert interp.env.get('x') == 30


def test_any_bare_genexpr():
    interp = run("x = any(n > 5 for n in [1, 2, 3])\n")
    assert interp.env.get('x') is False


def test_all_bare_genexpr():
    interp = run("x = all(n > 0 for n in [1, 2, 3])\n")
    assert interp.env.get('x') is True


def test_sorted_bare_genexpr():
    interp = run("x = sorted(n for n in [3, 1, 2])\n")
    assert interp.env.get('x') == [1, 2, 3]


def test_bare_genexpr_with_condition():
    interp = run("x = sum(n for n in range(10) if n % 2 == 0)\n")
    assert interp.env.get('x') == 20


def test_double_parens_still_works():
    interp = run("x = sum((n * n for n in range(5)))\n")
    assert interp.env.get('x') == 30


def test_normal_multi_arg_call_unaffected():
    interp = run("""
def f(a, b):
    return a + b

r = f(1, 2)
""")
    assert interp.env.get('r') == 3


def test_bare_genexpr_followed_by_comma_is_a_parse_error():
    # Ambiguous in Python too -- a bare genexpr is only allowed when it's
    # the call's sole argument.
    import pytest
    from el.parser import ParseError
    with pytest.raises(Exception):
        run("""
def f(a, b):
    return 1

r = f(n for n in range(3), 2)
""")
