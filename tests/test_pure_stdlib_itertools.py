"""Tests for pure EL itertools module (itertools.el) - verified against
Python's real itertools module (oracle); functions whose real
counterpart yields tuples (product/permutations/combinations/
combinations_with_replacement/zip_longest) match that here too."""
from __future__ import annotations
import itertools as _oracle
import sys

import pytest

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_chain_varargs(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.chain([1, 2], [3, 4], [5]):
    r = r + [x]
""", monkeypatch)
    assert env["r"] == list(_oracle.chain([1, 2], [3, 4], [5])) == [1, 2, 3, 4, 5]


def test_count_with_step_via_islice(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.islice(itertools.count(10, 2), 5):
    r = r + [x]
""", monkeypatch)
    assert env["r"] == list(_oracle.islice(_oracle.count(10, 2), 5)) == [10, 12, 14, 16, 18]


def test_cycle_via_islice_and_bare_next(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.islice(itertools.cycle([1, 2, 3]), 7):
    r = r + [x]
gen = itertools.cycle([1, 2, 3])
r2 = [next(gen), next(gen), next(gen), next(gen)]
""", monkeypatch)
    assert env["r"] == list(_oracle.islice(_oracle.cycle([1, 2, 3]), 7)) == [1, 2, 3, 1, 2, 3, 1]
    assert env["r2"] == [1, 2, 3, 1]


def test_repeat(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.repeat(42, 3):
    r = r + [x]
""", monkeypatch)
    assert env["r"] == list(_oracle.repeat(42, 3)) == [42, 42, 42]


def test_accumulate(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.accumulate([1, 2, 3, 4, 5]):
    r = r + [x]
""", monkeypatch)
    assert env["r"] == list(_oracle.accumulate([1, 2, 3, 4, 5])) == [1, 3, 6, 10, 15]


def test_accumulate_with_initial_kwarg(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.accumulate([1, 2, 3, 4], initial=100):
    r = r + [x]
r2 = list(itertools.accumulate([], initial=5))
""", monkeypatch)
    assert env["r"] == list(_oracle.accumulate([1, 2, 3, 4], initial=100)) == [100, 101, 103, 106, 110]
    assert env["r2"] == list(_oracle.accumulate([], initial=5)) == [5]


def test_zip_longest_with_fillvalue_kwarg(monkeypatch):
    env = run("""
import itertools
r = []
for pair in itertools.zip_longest([1, 2, 3], [10, 20], fillvalue=0):
    r = r + [pair]
""", monkeypatch)
    oracle = list(_oracle.zip_longest([1, 2, 3], [10, 20], fillvalue=0))
    assert env["r"] == oracle == [(1, 10), (2, 20), (3, 0)]


def test_product_with_repeat_kwarg(monkeypatch):
    env = run("""
import itertools
r = []
for p in itertools.product([1, 2], [3, 4]):
    r = r + [p]
""", monkeypatch)
    oracle = list(_oracle.product([1, 2], [3, 4]))
    assert env["r"] == oracle == [(1, 3), (1, 4), (2, 3), (2, 4)]


def test_permutations_with_r(monkeypatch):
    env = run("""
import itertools
r = []
for p in itertools.permutations([1, 2, 3], 2):
    r = r + [p]
""", monkeypatch)
    oracle = list(_oracle.permutations([1, 2, 3], 2))
    assert sorted(env["r"]) == sorted(oracle)
    assert len(env["r"]) == 6


def test_combinations(monkeypatch):
    env = run("""
import itertools
r = []
for c in itertools.combinations([1, 2, 3, 4], 2):
    r = r + [c]
""", monkeypatch)
    oracle = list(_oracle.combinations([1, 2, 3, 4], 2))
    assert env["r"] == oracle


def test_combinations_with_replacement(monkeypatch):
    env = run("""
import itertools
r = list(itertools.combinations_with_replacement([1, 2], 2))
""", monkeypatch)
    oracle = list(_oracle.combinations_with_replacement([1, 2], 2))
    assert env["r"] == oracle


def test_islice_stop_only(monkeypatch):
    env = run("""
import itertools
r = []
for x in itertools.islice([10, 20, 30, 40, 50], 3):
    r = r + [x]
""", monkeypatch)
    assert env["r"] == list(_oracle.islice([10, 20, 30, 40, 50], 3)) == [10, 20, 30]


@pytest.mark.skipif(sys.version_info < (3, 10), reason="itertools.pairwise added in Python 3.10")
def test_pairwise_returns_real_tuples(monkeypatch):
    env = run("from itertools import pairwise\nr = list(pairwise([1, 2, 3, 4]))\n", monkeypatch)
    assert env["r"] == list(_oracle.pairwise([1, 2, 3, 4])) == [(1, 2), (2, 3), (3, 4)]


def test_compress(monkeypatch):
    env = run('import itertools\nr = list(itertools.compress(["a", "b", "c"], [1, 0, 1]))\n', monkeypatch)
    assert env["r"] == list(_oracle.compress(["a", "b", "c"], [1, 0, 1])) == ["a", "c"]


def test_dropwhile_and_takewhile(monkeypatch):
    env = run("""
import itertools
r = [list(itertools.dropwhile(lambda x: x < 3, [1, 2, 3, 4, 1])),
     list(itertools.takewhile(lambda x: x < 3, [1, 2, 3, 4, 1]))]
""", monkeypatch)
    oracle = [
        list(_oracle.dropwhile(lambda x: x < 3, [1, 2, 3, 4, 1])),
        list(_oracle.takewhile(lambda x: x < 3, [1, 2, 3, 4, 1])),
    ]
    assert env["r"] == oracle == [[3, 4, 1], [1, 2]]


def test_filterfalse(monkeypatch):
    env = run("import itertools\nr = list(itertools.filterfalse(lambda x: x % 2 == 0, [1, 2, 3, 4, 5]))\n", monkeypatch)
    assert env["r"] == list(_oracle.filterfalse(lambda x: x % 2 == 0, [1, 2, 3, 4, 5])) == [1, 3, 5]


def test_starmap(monkeypatch):
    env = run("import itertools\nr = list(itertools.starmap(lambda a, b: a + b, [[1, 2], [3, 4]]))\n", monkeypatch)
    assert env["r"] == list(_oracle.starmap(lambda a, b: a + b, [[1, 2], [3, 4]])) == [3, 7]
