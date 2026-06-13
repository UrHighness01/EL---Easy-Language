"""Tests for pure EL algorithm modules: heap, sorting, searching, deque."""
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


# ── heap ──────────────────────────────────────────────────────────────────────

def test_heap_push_pop(monkeypatch):
    env = run("""
import heap
h = []
heap.heappush(h, 5)
heap.heappush(h, 1)
heap.heappush(h, 3)
first = heap.heappop(h)
second = heap.heappop(h)
""", monkeypatch)
    assert env["first"] == 1
    assert env["second"] == 3


def test_heapify(monkeypatch):
    env = run("""
import heap
items = [5, 3, 8, 1, 2]
heap.heapify(items)
smallest = heap.heappop(items)
""", monkeypatch)
    assert env["smallest"] == 1


def test_nsmallest(monkeypatch):
    env = run("""
import heap
items = [5, 3, 8, 1, 2, 7, 4]
result = heap.nsmallest(3, items)
""", monkeypatch)
    assert sorted(env["result"]) == [1, 2, 3]


def test_nlargest(monkeypatch):
    env = run("""
import heap
items = [5, 3, 8, 1, 2, 7, 4]
result = heap.nlargest(3, items)
""", monkeypatch)
    assert sorted(env["result"], reverse=True) == [8, 7, 5]


def test_heap_peek(monkeypatch):
    env = run("""
import heap
h = []
heap.heappush(h, 10)
heap.heappush(h, 2)
heap.heappush(h, 5)
top = heap.peek(h)
""", monkeypatch)
    assert env["top"] == 2


# ── sorting ───────────────────────────────────────────────────────────────────

def test_quicksort(monkeypatch):
    env = run("""
import sorting
result = sorting.quicksort([5, 2, 8, 1, 9, 3])
""", monkeypatch)
    assert env["result"] == [1, 2, 3, 5, 8, 9]


def test_mergesort(monkeypatch):
    env = run("""
import sorting
result = sorting.mergesort([4, 2, 7, 1, 5])
""", monkeypatch)
    assert env["result"] == [1, 2, 4, 5, 7]


def test_heapsort(monkeypatch):
    env = run("""
import sorting
result = sorting.heapsort([3, 1, 4, 1, 5, 9, 2, 6])
""", monkeypatch)
    assert env["result"] == [1, 1, 2, 3, 4, 5, 6, 9]


def test_insertion_sort(monkeypatch):
    env = run("""
import sorting
result = sorting.insertion_sort([5, 3, 1, 4, 2])
""", monkeypatch)
    assert env["result"] == [1, 2, 3, 4, 5]


def test_is_sorted(monkeypatch):
    env = run("""
import sorting
t = sorting.is_sorted([1, 2, 3, 4])
f = sorting.is_sorted([1, 3, 2, 4])
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_bubble_sort(monkeypatch):
    env = run("""
import sorting
result = sorting.bubble_sort([3, 1, 2])
""", monkeypatch)
    assert env["result"] == [1, 2, 3]


# ── searching ─────────────────────────────────────────────────────────────────

def test_binary_search_found(monkeypatch):
    env = run("""
import searching
arr = [1, 3, 5, 7, 9, 11]
idx = searching.binary_search(arr, 7)
""", monkeypatch)
    assert env["idx"] == 3


def test_binary_search_not_found(monkeypatch):
    env = run("""
import searching
arr = [1, 3, 5, 7, 9]
idx = searching.binary_search(arr, 4)
""", monkeypatch)
    assert env["idx"] == -1


def test_linear_search(monkeypatch):
    env = run("""
import searching
arr = [10, 20, 30, 40]
idx = searching.linear_search(arr, 30)
""", monkeypatch)
    assert env["idx"] == 2


def test_find_first_occurrence(monkeypatch):
    env = run("""
import searching
arr = [1, 2, 2, 3, 2]
idx = searching.find_first_occurrence(arr, 2)
""", monkeypatch)
    assert env["idx"] == 1


def test_find_last_occurrence(monkeypatch):
    env = run("""
import searching
arr = [1, 2, 2, 2, 3]
idx = searching.find_last_occurrence(arr, 2)
""", monkeypatch)
    assert env["idx"] == 3


# ── deque ─────────────────────────────────────────────────────────────────────

def test_deque_appendright(monkeypatch):
    env = run("""
import deque
d = deque.deque([1, 2, 3])
deque.appendright(d, 4)
sz = deque.lendeque(d)
""", monkeypatch)
    assert env["sz"] == 4


def test_deque_appendleft(monkeypatch):
    env = run("""
import deque
d = deque.deque([1, 2, 3])
deque.appendleft(d, 0)
front = deque.peekleft(d)
""", monkeypatch)
    assert env["front"] == 0


def test_deque_popleft(monkeypatch):
    env = run("""
import deque
d = deque.deque([10, 20, 30])
popped = deque.popleft(d)
""", monkeypatch)
    assert env["popped"] == 10


def test_deque_popright(monkeypatch):
    env = run("""
import deque
d = deque.deque([10, 20, 30])
popped = deque.popright(d)
""", monkeypatch)
    assert env["popped"] == 30
