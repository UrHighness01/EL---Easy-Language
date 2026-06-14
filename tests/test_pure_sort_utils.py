"""Tests for sort_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_is_sorted(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.is_sorted([1, 2, 3])", monkeypatch)
    assert env["r"] is True

def test_is_sorted_false(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.is_sorted([3, 1, 2])", monkeypatch)
    assert env["r"] is False

def test_merge_sorted(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.merge_sorted([1, 3, 5], [2, 4, 6])\nc = len(r)", monkeypatch)
    assert env["c"] == 6

def test_nth_smallest(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.nth_smallest([3, 1, 4, 2], 0)", monkeypatch)
    assert env["r"] == 1

def test_nth_largest(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.nth_largest([3, 1, 4, 2], 0)", monkeypatch)
    assert env["r"] == 4

def test_bottom_n(monkeypatch):
    env = run("import sort_utils\nr = sort_utils.bottom_n([5, 3, 1, 4, 2], 3)\nc = len(r)", monkeypatch)
    assert env["c"] == 3
