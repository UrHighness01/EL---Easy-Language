"""Tests for pure EL heapq module (heapq.el) - verified against Python's
real heapq module (oracle) in both element order and exact result value."""
from __future__ import annotations
import heapq as _oracle
import random

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_heappush_heappop_order(monkeypatch):
    env = run("""
import heapq
h = []
heapq.heappush(h, 3)
heapq.heappush(h, 1)
heapq.heappush(h, 4)
heapq.heappush(h, 1)
heapq.heappush(h, 5)
r = [heapq.heappop(h), heapq.heappop(h), heapq.heappop(h), heapq.heappop(h), heapq.heappop(h)]
""", monkeypatch)
    oracle_h = []
    for v in (3, 1, 4, 1, 5):
        _oracle.heappush(oracle_h, v)
    oracle_r = [_oracle.heappop(oracle_h) for _ in range(5)]
    assert env["r"] == oracle_r == [1, 1, 3, 4, 5]


def test_heapify_matches_oracle_pop_order(monkeypatch):
    data = [9, 3, 7, 1, 8, 2, 6, 4, 5, 0]
    env = run(f"""
import heapq
h = {data}
heapq.heapify(h)
r = []
while len(h) > 0:
    r.append(heapq.heappop(h))
""", monkeypatch)
    oracle_h = list(data)
    _oracle.heapify(oracle_h)
    oracle_r = [_oracle.heappop(oracle_h) for _ in range(len(data))]
    assert env["r"] == oracle_r == sorted(data)


def test_heappushpop_and_heapreplace_match_oracle(monkeypatch):
    env = run("""
import heapq
h = [1, 3, 5]
heapq.heapify(h)
a = heapq.heappushpop(h, 0)
b = heapq.heapreplace(h, 10)
r = [a, b, h]
""", monkeypatch)
    oracle_h = [1, 3, 5]
    _oracle.heapify(oracle_h)
    a = _oracle.heappushpop(oracle_h, 0)
    b = _oracle.heapreplace(oracle_h, 10)
    assert env["r"] == [a, b, oracle_h]


def test_nlargest_nsmallest_match_oracle(monkeypatch):
    data = [5, 1, 9, 3, 7, 2, 8, 4, 6, 0]
    env = run(f"""
import heapq
a = heapq.nlargest(3, {data})
b = heapq.nsmallest(3, {data})
r = [a, b]
""", monkeypatch)
    assert env["r"] == [_oracle.nlargest(3, data), _oracle.nsmallest(3, data)]


def test_random_push_pop_sequences_match_oracle(monkeypatch):
    rng = random.Random(42)
    for _ in range(20):
        values = [rng.randint(-50, 50) for _ in range(rng.randint(1, 15))]
        env = run(f"""
import heapq
h = []
for v in {values}:
    heapq.heappush(h, v)
r = []
while len(h) > 0:
    r.append(heapq.heappop(h))
""", monkeypatch)
        assert env["r"] == sorted(values)
