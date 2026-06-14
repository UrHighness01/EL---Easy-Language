"""Tests for stats_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_mean(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.mean([1, 2, 3, 4, 5])", monkeypatch)
    assert abs(env["r"] - 3.0) < 0.001

def test_median_odd(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.median([1, 3, 5])", monkeypatch)
    assert abs(env["r"] - 3.0) < 0.001

def test_median_even(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.median([1, 2, 3, 4])", monkeypatch)
    assert abs(env["r"] - 2.5) < 0.001

def test_mode(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.mode([1, 2, 2, 3])", monkeypatch)
    assert env["r"] == 2

def test_stdev(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.stdev([1, 2, 3, 4, 5])", monkeypatch)
    assert env["r"] > 0

def test_range(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.range([3, 7, 1, 9])", monkeypatch)
    assert abs(env["r"] - 8.0) < 0.001

def test_min(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.min([3, 1, 4, 2])", monkeypatch)
    assert env["r"] == 1

def test_max(monkeypatch):
    env = run("import stats_utils\nr = stats_utils.max([3, 1, 4, 2])", monkeypatch)
    assert env["r"] == 4
