"""Regression test: sorted()'s error for an unknown keyword argument
says "sort()", not "sorted()" - a quirk of real CPython's own
implementation (sorted() delegates its keyword validation to
list.sort() internally), verified stable across Python 3.13 and 3.14.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_sorted_unexpected_keyword_says_sort_not_sorted():
    interp = run("""
caught = null
try:
    x = sorted([1, 2], cmp=1)
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "sort() got an unexpected keyword argument 'cmp'"
