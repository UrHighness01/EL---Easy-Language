"""Tests for set_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_make(monkeypatch):
    env = run("import set_utils\ns = set_utils.make([1, 2, 2, 3])\nc = len(s)", monkeypatch)
    assert env["c"] == 3

def test_add(monkeypatch):
    env = run("import set_utils\ns = set_utils.make([1])\ns2 = set_utils.add(s, 2)\nc = len(s2)", monkeypatch)
    assert env["c"] == 2

def test_has(monkeypatch):
    env = run("import set_utils\ns = set_utils.make([1, 2, 3])\nh1 = set_utils.has(s, 2)\nh2 = set_utils.has(s, 9)", monkeypatch)
    assert env["h1"] is True and env["h2"] is False

def test_union(monkeypatch):
    env = run("import set_utils\nu = set_utils.union([1, 2], [2, 3])\nc = len(u)", monkeypatch)
    assert env["c"] == 3

def test_intersection(monkeypatch):
    env = run("import set_utils\ni = set_utils.intersection([1, 2, 3], [2, 4])\nc = len(i)", monkeypatch)
    assert env["c"] == 1

def test_difference(monkeypatch):
    env = run("import set_utils\nd = set_utils.difference([1, 2, 3], [2])\nc = len(d)", monkeypatch)
    assert env["c"] == 2

def test_subset(monkeypatch):
    env = run("import set_utils\nr1 = set_utils.subset([1, 2], [1, 2, 3])\nr2 = set_utils.subset([1, 5], [1, 2, 3])", monkeypatch)
    assert env["r1"] is True and env["r2"] is False

def test_intersection_dedupes_duplicate_input(monkeypatch):
    env = run("import set_utils\ni = set_utils.intersection([1, 1, 2, 3], [1, 2])", monkeypatch)
    assert env["i"] == [1, 2]

def test_difference_dedupes_duplicate_input(monkeypatch):
    env = run("import set_utils\nd = set_utils.difference([1, 1, 2, 3], [2])", monkeypatch)
    assert env["d"] == [1, 3]

def test_remove(monkeypatch):
    env = run("import set_utils\ns = set_utils.make([1, 2, 3])\ns2 = set_utils.remove(s, 2)\nc = len(s2)", monkeypatch)
    assert env["c"] == 2
