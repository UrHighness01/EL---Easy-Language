"""Regression test: sorted(seq, key=...) must be stable (items that
compare equal under `key` keep their original relative order), like
real Python's sort. el_sorted previously broke this by tacking the
raw item on as a secondary sort key to "break ties", which actively
reordered ties among comparable items instead of preserving input
order.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_sorted_with_key_is_stable():
    interp = run("""
data = [(1, "x"), (1, "y"), (0, "z"), (1, "w")]
result = sorted(data, key=lambda p: p[0])
""")
    assert interp.env.get("result") == [(0, "z"), (1, "x"), (1, "y"), (1, "w")]


def test_sorted_with_key_is_stable_and_tuples_comparable():
    # The tie-breaking-by-item hack specifically affected ties among
    # otherwise-comparable items (e.g. tuples), since the hack's own
    # comparison of the raw items never raised and so never hit its
    # except-fallback.
    interp = run("""
data = [("b", 2), ("a", 2), ("c", 1)]
result = sorted(data, key=lambda x: x[1])
""")
    assert interp.env.get("result") == [("c", 1), ("b", 2), ("a", 2)]


def test_sorted_with_key_reverse_is_stable():
    interp = run("""
data = [("b", 2), ("a", 2), ("c", 1)]
result = sorted(data, key=lambda x: x[1], reverse=true)
""")
    assert interp.env.get("result") == [("b", 2), ("a", 2), ("c", 1)]
