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


# ── queue.Queue / queue.LifoQueue (real Python's own naming/API) ──────────────

def test_queue_class_matches_real_python_api(monkeypatch):
    # Regression test: queue.Queue (real Python's class name and
    # put/get/qsize/empty/full API) wasn't implemented at all -
    # "Attribute 'Queue' not found" - only this module's own
    # queue.create()/put/get/size naming was.
    env = run("""
import queue
q = queue.Queue()
q.put(1)
q.put(2)
q.put(3)
first = q.get()
size = q.qsize()
is_empty = q.empty()
""", monkeypatch)
    assert env["first"] == 1
    assert env["size"] == 2
    assert env["is_empty"] is False


def test_queue_full_and_empty_raise(monkeypatch):
    env = run("""
import queue
fq = queue.Queue(maxsize=1)
fq.put(1)
full_caught = false
try:
    fq.put(2)
except queue.Full:
    full_caught = true

eq = queue.Queue()
empty_caught = false
try:
    eq.get()
except queue.Empty:
    empty_caught = true
""", monkeypatch)
    assert env["full_caught"] is True
    assert env["empty_caught"] is True


def test_lifo_queue(monkeypatch):
    env = run("""
import queue
lq = queue.LifoQueue()
lq.put(1)
lq.put(2)
first = lq.get()
second = lq.get()
""", monkeypatch)
    assert env["first"] == 2
    assert env["second"] == 1


def test_priority_queue_full_and_empty_raise_and_nowait(monkeypatch):
    # Regression test: queue.PriorityQueue previously had no maxsize/
    # full(), returned null from get() on empty instead of raising
    # Empty (unlike its Queue/LifoQueue/SimpleQueue siblings in this
    # module), and had no qsize()/put_nowait()/get_nowait().
    env = run("""
import queue
pq = queue.PriorityQueue(maxsize=1)
pq.put(1, "only")
full_caught = false
try:
    pq.put_nowait(2, "second")
except queue.Full:
    full_caught = true

size_before = pq.qsize()
v = pq.get_nowait()
size_after = pq.qsize()

empty_caught = false
try:
    pq.get()
except queue.Empty:
    empty_caught = true
""", monkeypatch)
    assert env["full_caught"] is True
    assert env["size_before"] == 1
    assert env["v"] == "only"
    assert env["size_after"] == 0
    assert env["empty_caught"] is True


def test_simple_queue(monkeypatch):
    """queue.SimpleQueue was missing from the pure queue overlay
    ("Attribute 'SimpleQueue' not found")."""
    env = run("""
import queue
q = queue.SimpleQueue()
q.put(1)
q.put_nowait(2)
size = q.qsize()
empty1 = q.empty()
a = q.get()
b = q.get_nowait()
empty2 = q.empty()
caught = false
try:
    q.get()
except queue.Empty:
    caught = true
""", monkeypatch)
    assert env["size"] == 2
    assert env["empty1"] is False
    assert env["a"] == 1 and env["b"] == 2
    assert env["empty2"] is True
    assert env["caught"] is True
