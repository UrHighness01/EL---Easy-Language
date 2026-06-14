"""Tests for binary_search module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_search_found(monkeypatch):
    env = run("import binary_search\nr = binary_search.search([1, 3, 5, 7, 9], 5)", monkeypatch)
    assert env["r"] == 2

def test_search_not_found(monkeypatch):
    env = run("import binary_search\nr = binary_search.search([1, 3, 5, 7, 9], 4)", monkeypatch)
    assert env["r"] == -1

def test_search_empty(monkeypatch):
    env = run("import binary_search\nr = binary_search.search([], 1)", monkeypatch)
    assert env["r"] == -1

def test_search_first(monkeypatch):
    env = run("import binary_search\nr = binary_search.find_first([1, 2, 2, 2, 3], 2)", monkeypatch)
    assert env["r"] == 1

def test_search_last(monkeypatch):
    env = run("import binary_search\nr = binary_search.find_last([1, 2, 2, 2, 3], 2)", monkeypatch)
    assert env["r"] == 3

def test_leftmost(monkeypatch):
    env = run("import binary_search\nr = binary_search.leftmost([1, 2, 2, 4], 2)", monkeypatch)
    assert env["r"] == 1

def test_rightmost(monkeypatch):
    env = run("import binary_search\nr = binary_search.rightmost([1, 2, 2, 4], 2)", monkeypatch)
    assert env["r"] == 2

def test_lower_bound(monkeypatch):
    env = run("import binary_search\nr = binary_search.lower_bound([1, 3, 5, 7], 4)", monkeypatch)
    assert env["r"] == 2

def test_upper_bound(monkeypatch):
    env = run("import binary_search\nr = binary_search.upper_bound([1, 3, 5, 7], 5)", monkeypatch)
    assert env["r"] == 3

def test_search_strings(monkeypatch):
    env = run("import binary_search\nr = binary_search.search([\"a\", \"b\", \"c\"], \"b\")", monkeypatch)
    assert env["r"] == 1
