"""Tests for iter_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_take(monkeypatch):
    env = run("import iter_utils\nr = iter_utils.take([1,2,3,4,5], 3)\nc = len(r)", monkeypatch)
    assert env["c"] == 3

def test_drop(monkeypatch):
    env = run("import iter_utils\nr = iter_utils.drop([1,2,3,4,5], 2)\nc = len(r)", monkeypatch)
    assert env["c"] == 3

def test_enumerate(monkeypatch):
    env = run("import iter_utils\nr = iter_utils.enumerate([\"a\", \"b\"])\nc = len(r)", monkeypatch)
    assert env["c"] == 2

def test_zip_lists(monkeypatch):
    env = run("import iter_utils\nr = iter_utils.zip_lists([1,2], [\"a\",\"b\"])\nc = len(r)", monkeypatch)
    assert env["c"] == 2
