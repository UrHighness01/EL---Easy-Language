"""Tests for pure EL statistics module (statistics.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_mean(monkeypatch):
    env = run("""
import statistics
m = statistics.mean([2, 4, 6, 8, 10])
""", monkeypatch)
    assert env["m"] == 6.0


def test_median_odd(monkeypatch):
    env = run("""
import statistics
m = statistics.median([1, 3, 5, 7, 9])
""", monkeypatch)
    assert env["m"] == 5


def test_median_even(monkeypatch):
    env = run("""
import statistics
m = statistics.median([1, 2, 3, 4])
""", monkeypatch)
    assert env["m"] == 2.5


def test_mode(monkeypatch):
    env = run("""
import statistics
m = statistics.mode([1, 2, 2, 3, 2, 4])
""", monkeypatch)
    assert env["m"] == 2


def test_variance_population(monkeypatch):
    env = run("""
import statistics
v = statistics.variance([2, 4, 4, 4, 5, 5, 7, 9], false)
""", monkeypatch)
    assert abs(env["v"] - 4.0) < 0.01


def test_stdev(monkeypatch):
    env = run("""
import statistics
s = statistics.stdev([2, 4, 4, 4, 5, 5, 7, 9], false)
""", monkeypatch)
    assert abs(env["s"] - 2.0) < 0.01


def test_min_max(monkeypatch):
    env = run("""
import statistics
mn = statistics.min_value([5, 3, 8, 1, 2])
mx = statistics.max_value([5, 3, 8, 1, 2])
""", monkeypatch)
    assert env["mn"] == 1
    assert env["mx"] == 8


def test_sum_product(monkeypatch):
    env = run("""
import statistics
s = statistics.sum_values([1, 2, 3, 4, 5])
p = statistics.product_values([1, 2, 3, 4, 5])
""", monkeypatch)
    assert env["s"] == 15
    assert env["p"] == 120


def test_range_value(monkeypatch):
    env = run("""
import statistics
r = statistics.range_value([3, 1, 7, 2, 9])
""", monkeypatch)
    assert env["r"] == 8


def test_correlation(monkeypatch):
    env = run("""
import statistics
c = statistics.correlation([1, 2, 3, 4, 5], [2, 4, 6, 8, 10])
""", monkeypatch)
    assert abs(env["c"] - 1.0) < 0.001


def test_pstdev_and_pvariance(monkeypatch):
    env = run("""
import statistics
s = statistics.pstdev([1, 2, 3, 4, 5])
v = statistics.pvariance([1, 2, 3, 4, 5])
""", monkeypatch)
    assert abs(env["s"] - 1.4142135623730951) < 1e-9
    assert env["v"] == 2


def test_median_low_and_high(monkeypatch):
    env = run("""
import statistics
lo = statistics.median_low([1, 2, 3, 4])
hi = statistics.median_high([1, 2, 3, 4])
""", monkeypatch)
    assert env["lo"] == 2
    assert env["hi"] == 3


def test_multimode(monkeypatch):
    env = run("""
import statistics
r = statistics.multimode([1, 1, 2, 2, 3])
""", monkeypatch)
    assert env["r"] == [1, 2]


def test_fmean(monkeypatch):
    env = run("""
import statistics
r = statistics.fmean([1, 2, 3, 4, 5])
""", monkeypatch)
    assert env["r"] == 3.0


def test_quantiles(monkeypatch):
    env = run("""
import statistics
q1 = statistics.quantiles([1, 2, 3, 4])
q2 = statistics.quantiles([1, 2, 3, 4, 5, 6], n=3)
""", monkeypatch)
    assert env["q1"] == [1.25, 2.5, 3.75]
    assert env["q2"] == [2.3333333333333335, 4.666666666666667]
