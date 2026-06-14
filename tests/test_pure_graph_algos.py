"""Tests for graph_algos module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_bfs_simple(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
r = graph_algos.bfs(g, "A")
cnt = len(r)
""", monkeypatch)
    assert env["cnt"] == 4

def test_bfs_order(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B", "C"], "B": ["D"], "C": ["E"], "D": [], "E": []}
r = graph_algos.bfs(g, "A")
first = r[0]
""", monkeypatch)
    assert env["first"] == "A"

def test_dfs_simple(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
r = graph_algos.dfs(g, "A")
cnt = len(r)
""", monkeypatch)
    assert env["cnt"] == 4
