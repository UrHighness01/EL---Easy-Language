"""Tests for list_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_flatten(monkeypatch):
    env = run("import list_utils\nr = list_utils.flatten([[1, 2], [3], [4, 5]])\nc = len(r)", monkeypatch)
    assert env["c"] == 5

def test_unique(monkeypatch):
    env = run("import list_utils\nr = list_utils.unique([1, 2, 2, 3, 1])\nc = len(r)", monkeypatch)
    assert env["c"] == 3

def test_intersection(monkeypatch):
    env = run("import list_utils\nr = list_utils.intersection([1, 2, 3], [2, 3, 4])\nc = len(r)", monkeypatch)
    assert env["c"] == 2

def test_difference(monkeypatch):
    env = run("import list_utils\nr = list_utils.difference([1, 2, 3], [2, 4])\nc = len(r)", monkeypatch)
    assert env["c"] == 2

def test_union(monkeypatch):
    env = run("import list_utils\nr = list_utils.union([1, 2], [2, 3])\nc = len(r)", monkeypatch)
    assert env["c"] == 3

def test_chunk(monkeypatch):
    env = run("import list_utils\nr = list_utils.chunk([1, 2, 3, 4, 5], 2)\nc = len(r)", monkeypatch)
    assert env["c"] == 3
