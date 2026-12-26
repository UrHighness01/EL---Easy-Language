"""Tests for pure EL bisect module (bisect.el) - verified against Python's
real bisect module (oracle)."""
from __future__ import annotations
import bisect as _oracle
import random

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_bisect_left_right_basic(monkeypatch):
    env = run("""
import bisect
a = bisect.bisect_left([1, 3, 3, 5], 3)
b = bisect.bisect_right([1, 3, 3, 5], 3)
c = bisect.bisect([1, 3, 3, 5], 3)
r = [a, b, c]
""", monkeypatch)
    data = [1, 3, 3, 5]
    assert env["r"] == [
        _oracle.bisect_left(data, 3),
        _oracle.bisect_right(data, 3),
        _oracle.bisect(data, 3),
    ] == [1, 3, 3]


def test_bisect_with_lo_hi_bounds(monkeypatch):
    env = run("""
import bisect
r = bisect.bisect_left([1, 2, 3, 4, 5, 6], 3, 2, 5)
""", monkeypatch)
    assert env["r"] == _oracle.bisect_left([1, 2, 3, 4, 5, 6], 3, 2, 5)


def test_insort_left_and_right_tie_placement(monkeypatch):
    env = run("""
import bisect
l1 = [1, 3, 3, 5]
bisect.insort_left(l1, 3)
l2 = [1, 3, 3, 5]
bisect.insort_right(l2, 3)
r = [l1, l2]
""", monkeypatch)
    oracle_l1 = [1, 3, 3, 5]
    _oracle.insort_left(oracle_l1, 3)
    oracle_l2 = [1, 3, 3, 5]
    _oracle.insort_right(oracle_l2, 3)
    assert env["r"] == [oracle_l1, oracle_l2]


def test_insort_keeps_list_sorted(monkeypatch):
    env = run("""
import bisect
l = [1, 3, 5]
bisect.insort(l, 4)
bisect.insort(l, 0)
bisect.insort(l, 6)
r = l
""", monkeypatch)
    assert env["r"] == sorted([1, 3, 5, 4, 0, 6])


def test_random_bisect_and_insort_match_oracle(monkeypatch):
    rng = random.Random(7)
    for _ in range(20):
        base = sorted(rng.randint(-50, 50) for _ in range(rng.randint(0, 15)))
        x = rng.randint(-50, 50)
        env = run(f"""
import bisect
a = {base}
l_left = {base}
bisect.insort_left(l_left, {x})
l_right = {base}
bisect.insort_right(l_right, {x})
r = [bisect.bisect_left(a, {x}), bisect.bisect_right(a, {x}), l_left, l_right]
""", monkeypatch)
        oracle_left = list(base)
        _oracle.insort_left(oracle_left, x)
        oracle_right = list(base)
        _oracle.insort_right(oracle_right, x)
        assert env["r"] == [
            _oracle.bisect_left(base, x),
            _oracle.bisect_right(base, x),
            oracle_left,
            oracle_right,
        ]


def test_bisect_and_insort_with_key(monkeypatch):
    # Regression test: bisect/insort had no `key=` parameter at all
    # ("bisect() got an unexpected keyword argument 'key'"), despite
    # real Python's bisect module supporting it since 3.10. Real
    # Python applies key() to list items but NOT to the search value x
    # for bisect_left/bisect_right/bisect, while insort_left/
    # insort_right/insort (which insert the raw item x) apply key(x)
    # internally for the comparison, then insert x unchanged.
    env = run("""
import bisect
data = [(1, "a"), (3, "b"), (5, "c")]
idx_left = bisect.bisect_left(data, 3, key=lambda t: t[0])
idx_right = bisect.bisect(data, 3, key=lambda t: t[0])
bisect.insort(data, (4, "d"), key=lambda t: t[0])
""", monkeypatch)
    assert env["idx_left"] == 1
    assert env["idx_right"] == 2
    assert env["data"] == [(1, "a"), (3, "b"), (4, "d"), (5, "c")]
