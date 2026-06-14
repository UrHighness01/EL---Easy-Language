"""Tests for random_pure module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_random_create(monkeypatch):
    env = run("import random_pure\nr = random_pure.create(42)", monkeypatch)
    assert env["r"] is not None

def test_random_next_int(monkeypatch):
    env = run("import random_pure\nr = random_pure.create(1)\nv = random_pure.next_int(r)", monkeypatch)
    assert env["v"] > 0

def test_random_randint_range(monkeypatch):
    env = run("import random_pure\nr = random_pure.create(5)\nv = random_pure.randint(r, 1, 10)", monkeypatch)
    assert env["v"] >= 1 and env["v"] <= 10

def test_random_choice(monkeypatch):
    env = run("import random_pure\nr = random_pure.create(3)\nv = random_pure.choice(r, [10, 20, 30])", monkeypatch)
    assert env["v"] in [10, 20, 30]

def test_random_shuffle_len(monkeypatch):
    env = run("import random_pure\nr = random_pure.create(7)\nl = [1, 2, 3, 4, 5]\ns = random_pure.shuffle(r, l)\nc = len(s)", monkeypatch)
    assert env["c"] == 5

def test_graph_dfs_has_start(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B"], "B": ["C"], "C": []}
r = graph_algos.bfs(g, "A")
""", monkeypatch)
    assert "A" in env["r"]

def test_graph_topo(monkeypatch):
    env = run("""import graph_algos
g = {"A": ["B"], "B": ["C"], "C": []}
r = graph_algos.topological_sort(g)
""", monkeypatch)
    assert len(env["r"]) == 3
