"""Tests for min()/max()'s key= and default= keyword arguments.

Previously min()/max() only ever took plain positional values or a
single iterable with no kwarg support at all -- key=func (e.g.
max(items, key=abs)) raised "got an unexpected keyword argument 'key'",
even though sorted() already supported key= via the same underlying
pattern.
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


def test_max_with_key():
    interp = run("x = max([1, -5, 3], key=abs)\n")
    assert interp.env.get('x') == -5


def test_min_with_key():
    interp = run("x = min([1, -5, 3], key=abs)\n")
    assert interp.env.get('x') == 1


def test_max_with_key_on_strings():
    interp = run('x = max(["a", "bbb", "cc"], key=len)\n')
    assert interp.env.get('x') == "bbb"


def test_max_no_key_single_iterable_unchanged():
    interp = run("x = max([1, 5, 3])\n")
    assert interp.env.get('x') == 5


def test_max_multiple_positional_args_unchanged():
    interp = run("x = max(1, 5, 3)\n")
    assert interp.env.get('x') == 5


def test_min_multiple_positional_args_unchanged():
    interp = run("x = min(1, 5, 3)\n")
    assert interp.env.get('x') == 1


def test_min_empty_iterable_with_default():
    interp = run("x = min([], default=99)\n")
    assert interp.env.get('x') == 99


def test_max_empty_iterable_with_default():
    interp = run("x = max([], default=-1)\n")
    assert interp.env.get('x') == -1


def test_min_empty_iterable_without_default_raises():
    import pytest
    with pytest.raises(Exception):
        run("x = min([])\n")


def test_min_max_empty_iterable_without_default_raises_catchable_value_error():
    # Regression test: min([])/max([]) with no default raised a plain
    # Python RuntimeError, so `except ValueError:` (what real Python
    # raises) couldn't catch it at all.
    interp = run("""
caught_min = ""
try:
    x = min([])
except ValueError as e:
    caught_min = str(e)

caught_max = ""
try:
    y = max([])
except ValueError as e:
    caught_max = str(e)
""")
    # Real Python's exact wording: "min()/max() iterable argument is
    # empty" (not the older "arg is an empty sequence").
    assert interp.env.get('caught_min') == "min() iterable argument is empty"
    assert interp.env.get('caught_max') == "max() iterable argument is empty"


def test_min_with_key_and_lambda_like_function():
    interp = run("""
def neg(x):
    return -x

x = min([1, 2, 3], key=neg)
""")
    assert interp.env.get('x') == 3
