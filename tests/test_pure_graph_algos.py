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

def test_topological_sort_simple(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
r = graph_algos.topological_sort(g)
""", monkeypatch)
    order = env["r"]
    pos = {name: i for i, name in enumerate(order)}
    assert sorted(order) == ["A", "B", "C", "D"]
    assert pos["A"] < pos["B"] < pos["D"]
    assert pos["A"] < pos["C"] < pos["D"]

def test_topological_sort_diamond_with_cross_edge_no_duplicates(monkeypatch):
    # A node (B) reachable from two different ancestors (A directly,
    # and C) before it has actually finished processing must appear
    # exactly once in the result, in a position that still respects
    # every edge - not twice, and not finished before a dependency
    # that points to it (the earlier bug here either duplicated B or
    # finished C before B even though C depends on B).
    env = run("""import graph_algos
g = {"A": ["B", "C"], "B": ["D"], "C": ["B"], "D": []}
r = graph_algos.topological_sort(g)
""", monkeypatch)
    order = env["r"]
    assert order.count("B") == 1
    assert order.count("C") == 1
    pos = {name: i for i, name in enumerate(order)}
    assert pos["A"] < pos["B"]
    assert pos["A"] < pos["C"]
    assert pos["C"] < pos["B"]
    assert pos["B"] < pos["D"]

def test_topological_sort_duplicate_neighbor_entry(monkeypatch):
    env = run("""import graph_algos
g = {"X": ["Y", "Y"], "Y": []}
r = graph_algos.topological_sort(g)
""", monkeypatch)
    assert env["r"] == ["X", "Y"]
