"""Regression test: the pure EL itertools.product/permutations/
combinations/combinations_with_replacement yielded plain lists instead
of tuples - unlike Python's real itertools (and unlike EL's own
FFI-backed itertools.py, which already delegated to the real module and
so already returned tuples). This only affected the pure-stdlib path.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_product_yields_tuples(monkeypatch):
    env = run("""
import itertools
r = list(itertools.product([1, 2], [3, 4]))
""", monkeypatch)
    assert env["r"] == [(1, 3), (1, 4), (2, 3), (2, 4)]
    assert all(isinstance(x, tuple) for x in env["r"])


def test_permutations_yields_tuples(monkeypatch):
    env = run("""
import itertools
r = list(itertools.permutations([1, 2], 2))
""", monkeypatch)
    assert env["r"] == [(1, 2), (2, 1)]
    assert all(isinstance(x, tuple) for x in env["r"])


def test_combinations_yields_tuples(monkeypatch):
    env = run("""
import itertools
r = list(itertools.combinations([1, 2, 3], 2))
""", monkeypatch)
    assert env["r"] == [(1, 2), (1, 3), (2, 3)]
    assert all(isinstance(x, tuple) for x in env["r"])


def test_combinations_with_replacement_yields_tuples(monkeypatch):
    env = run("""
import itertools
r = list(itertools.combinations_with_replacement([1, 2], 2))
""", monkeypatch)
    assert env["r"] == [(1, 1), (1, 2), (2, 2)]
    assert all(isinstance(x, tuple) for x in env["r"])
