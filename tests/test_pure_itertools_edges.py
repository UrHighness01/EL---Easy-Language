"""Regression tests for edge cases in pure_itertools.el:
- combinations(iterable, len(iterable)) returned the original string as a
  single element instead of a list of characters, and aliased the input.
- islice()/drop() did not clamp negative offsets, so Python-style negative
  indexing wrapped around and duplicated elements.
- unique() keyed its seen-set by str(elem), so 1 and "1" collided.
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


def test_drop_negative_count(monkeypatch):
    env = run("""
import pure_itertools
r = pure_itertools.drop([1, 2, 3], -1)
""", monkeypatch)
    assert env["r"] == [1, 2, 3]


def test_islice_negative_bounds(monkeypatch):
    env = run("""
import pure_itertools
a = pure_itertools.islice([1, 2, 3, 4], -2, 2)
b = pure_itertools.islice([1, 2, 3, 4], 2, -1)
""", monkeypatch)
    assert env["a"] == [1, 2]
    assert env["b"] == []


def test_combinations_full_length_string(monkeypatch):
    env = run("""
import pure_itertools
r = pure_itertools.combinations("ab", 2)
""", monkeypatch)
    assert env["r"] == [["a", "b"]]


def test_combinations_full_length_does_not_alias_input(monkeypatch):
    env = run("""
import pure_itertools
src = [1, 2]
res = pure_itertools.combinations(src, 2)
src[0] = 9
""", monkeypatch)
    assert env["res"] == [[1, 2]]


def test_unique_distinguishes_int_and_str(monkeypatch):
    env = run("""
import pure_itertools
r = pure_itertools.unique([1, "1", 2, 1])
""", monkeypatch)
    assert env["r"] == [1, "1", 2]


def test_unique_handles_unhashable_values(monkeypatch):
    env = run("""
import pure_itertools
r = pure_itertools.unique([[1], [1], [2]])
""", monkeypatch)
    assert env["r"] == [[1], [2]]
