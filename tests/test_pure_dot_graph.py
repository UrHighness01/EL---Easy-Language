"""Tests for dot_graph module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_graph_undirected(monkeypatch):
    env = run("import dot_graph\ng = dot_graph.graph(\"G\")\nr = dot_graph.render(g)", monkeypatch)
    assert "graph G" in env["r"]

def test_graph_directed(monkeypatch):
    env = run("import dot_graph\ng = dot_graph.graph(\"D\", true)\nr = dot_graph.render(g)", monkeypatch)
    assert "digraph D" in env["r"]

def test_graph_node(monkeypatch):
    env = run("""import dot_graph
g = dot_graph.graph("G")
dot_graph.node(g, "A")
r = dot_graph.render(g)
""", monkeypatch)
    assert "A;" in env["r"]

def test_graph_edge(monkeypatch):
    env = run("""import dot_graph
g = dot_graph.graph("G")
dot_graph.edge(g, "A", "B")
r = dot_graph.render(g)
""", monkeypatch)
    assert "--" in env["r"]

def test_graph_directed_edge(monkeypatch):
    env = run("""import dot_graph
g = dot_graph.graph("D", true)
dot_graph.edge(g, "A", "B")
r = dot_graph.render(g)
""", monkeypatch)
    assert "->" in env["r"]

def test_graph_node_attrs_formatted_correctly(monkeypatch):
    env = run("""import dot_graph
g = dot_graph.graph("G")
dot_graph.node(g, "A", color="red", shape="box")
r = dot_graph.render(g)
""", monkeypatch)
    assert 'A [color="red", shape="box"];' in env["r"]

def test_graph_edge_attrs_formatted_correctly(monkeypatch):
    env = run("""import dot_graph
g = dot_graph.graph("G")
dot_graph.edge(g, "A", "B", label="x")
r = dot_graph.render(g)
""", monkeypatch)
    assert 'A -- B [label="x"];' in env["r"]
