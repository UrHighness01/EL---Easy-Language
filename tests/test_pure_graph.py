"""Tests for pure EL graph module (graph.el)."""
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


def test_create_add_node(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
n = graph.node_count(g)
""", monkeypatch)
    assert env["n"] == 2


def test_add_edge_directed(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_edge(g, 'A', 'B', 1)
has_ab = graph.has_edge(g, 'A', 'B')
has_ba = graph.has_edge(g, 'B', 'A')
""", monkeypatch)
    assert env["has_ab"] is True
    assert env["has_ba"] is False


def test_add_undirected_edge(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_undirected_edge(g, 'A', 'B', 1)
has_ab = graph.has_edge(g, 'A', 'B')
has_ba = graph.has_edge(g, 'B', 'A')
""", monkeypatch)
    assert env["has_ab"] is True
    assert env["has_ba"] is True


def test_has_node(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'X')
t = graph.has_node(g, 'X')
f = graph.has_node(g, 'Y')
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_get_neighbors(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_node(g, 'C')
graph.add_edge(g, 'A', 'B', 1)
graph.add_edge(g, 'A', 'C', 2)
neighbors = graph.get_neighbors(g, 'A')
count = len(neighbors)
""", monkeypatch)
    assert env["count"] == 2


def test_bfs(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_node(g, 'C')
graph.add_node(g, 'D')
graph.add_edge(g, 'A', 'B', 1)
graph.add_edge(g, 'A', 'C', 1)
graph.add_edge(g, 'B', 'D', 1)
visited = graph.bfs(g, 'A')
count = len(visited)
""", monkeypatch)
    assert env["count"] == 4


def test_edge_count(monkeypatch):
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_node(g, 'C')
graph.add_edge(g, 'A', 'B', 1)
graph.add_edge(g, 'B', 'C', 1)
e = graph.edge_count(g)
""", monkeypatch)
    assert env["e"] == 2


def test_add_edge_zero_weight_preserved(monkeypatch):
    # add_edge used a falsy check ("if weight:") to decide whether a
    # weight was supplied, which silently replaced an explicit 0 weight
    # with the default of 1 (0 is falsy in EL, same as Python). A
    # zero-weight edge is legitimate (e.g. a free transition), so it
    # must be stored as 0, and dijkstra's shortest path through it must
    # reflect that 0 cost rather than treating it as cost 1.
    env = run("""
import graph
g = graph.create_graph()
graph.add_node(g, 'A')
graph.add_node(g, 'B')
graph.add_node(g, 'C')
graph.add_edge(g, 'A', 'B', 0)
neighbors = graph.get_neighbors(g, 'A')
edge_weight = g['edges']['A'][0]['weight']
graph.add_edge(g, 'B', 'C', 5)
result = graph.dijkstra(g, 'A', 'C')
dist = result['distance']
""", monkeypatch)
    assert env["edge_weight"] == 0
    assert env["dist"] == 5
