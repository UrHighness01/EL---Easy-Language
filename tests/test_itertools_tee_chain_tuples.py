"""Regression tests for pure EL itertools gaps found while probing:

1. itertools.tee wasn't implemented at all ("Attribute 'tee' not
   found").

2. itertools.chain.from_iterable raised "Left side of '.' must be a
   module, class, or instance" - chain was a plain generator function
   with no .from_iterable attribute at all (real Python's itertools.chain
   is a class exposing it as a classmethod).

3. itertools.zip_longest yielded plain lists instead of tuples, unlike
   Python's real zip_longest (the same category of bug fixed for
   product/permutations/combinations two cycles ago).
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


def test_tee_returns_independent_copies():
    interp = run_code("""
import itertools
a, b = itertools.tee([1, 2, 3])
ra = list(a)
rb = list(b)
""")
    assert interp.env.get("ra") == [1, 2, 3]
    assert interp.env.get("rb") == [1, 2, 3]


def test_chain_from_iterable():
    interp = run_code("""
import itertools
r = list(itertools.chain.from_iterable([[1, 2], [3, 4]]))
""")
    assert interp.env.get("r") == [1, 2, 3, 4]


def test_zip_longest_yields_tuples():
    interp = run_code("""
import itertools
r = list(itertools.zip_longest([1, 2, 3], [4, 5], fillvalue=0))
""")
    assert interp.env.get("r") == [(1, 4), (2, 5), (3, 0)]
    assert all(isinstance(x, tuple) for x in interp.env.get("r"))


def test_batched():
    """itertools.batched (Python 3.12+) didn't exist at all."""
    interp = run_code("""
import itertools
r = list(itertools.batched([1, 2, 3, 4, 5], 2))
exact = list(itertools.batched([1, 2, 3, 4], 2))
""")
    assert interp.env.get("r") == [(1, 2), (3, 4), (5,)]
    assert interp.env.get("exact") == [(1, 2), (3, 4)]


def test_batched_strict_rejects_incomplete_final_batch():
    interp = run_code("""
import itertools
caught = false
try:
    list(itertools.batched([1, 2, 3], 2, strict=true))
except ValueError:
    caught = true
""")
    assert interp.env.get("caught") is True
