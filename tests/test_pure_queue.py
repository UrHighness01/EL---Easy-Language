"""Tests for pure EL queue module (pure_stdlib/queue.el)."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_queue_create(monkeypatch):
    env = run("import queue\nq = queue.create()\ns = q.size()", monkeypatch)
    assert env["s"] == 0

def test_queue_put_get(monkeypatch):
    env = run("import queue\nq = queue.create()\nq.put(42)\nv = q.get()", monkeypatch)
    assert env["v"] == 42

def test_queue_fifo_order(monkeypatch):
    env = run("import queue\nq = queue.create()\nq.put(1)\nq.put(2)\nv1 = q.get()\nv2 = q.get()", monkeypatch)
    assert env["v1"] == 1 and env["v2"] == 2

def test_queue_empty_get(monkeypatch):
    env = run("import queue\nq = queue.create()\nv = q.get()", monkeypatch)
    assert env["v"] is None

def test_queue_empty_check(monkeypatch):
    env = run("import queue\nq = queue.create()\ne1 = q.empty()\nq.put(1)\ne2 = q.empty()", monkeypatch)
    assert env["e1"] is True and env["e2"] is False

def test_queue_put_front(monkeypatch):
    env = run("import queue\nq = queue.create()\nq.put(2)\nq.put_front(1)\nv1 = q.get()\nv2 = q.get()", monkeypatch)
    assert env["v1"] == 1 and env["v2"] == 2

def test_stack_push_pop(monkeypatch):
    env = run("import queue\ns = queue.Stack()\ns.push(1)\ns.push(2)\npeek = s.peek()\nv1 = s.pop()\nv2 = s.pop()\nv3 = s.pop()", monkeypatch)
    assert env["peek"] == 2 and env["v1"] == 2 and env["v2"] == 1 and env["v3"] is None

def test_priority_queue(monkeypatch):
    env = run("""import queue
pq = queue.PriorityQueue()
pq.put(2, "second")
pq.put(1, "first")
pq.put(3, "third")
v1 = pq.get()
v2 = pq.get()
v3 = pq.get()
""", monkeypatch)
    assert env["v1"] == "first" and env["v2"] == "second" and env["v3"] == "third"

def test_queue_clear(monkeypatch):
    env = run("import queue\nq = queue.create()\nq.put(1)\nq.clear()\ns = q.size()", monkeypatch)
    assert env["s"] == 0
