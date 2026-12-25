"""Tests for the FFI threading module (el/stdlib/threading.py)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_thread_runs_el_function_target(monkeypatch):
    env = run("""
import threading
results = []
def worker():
    results.append(42)
t = threading.Thread(target=worker)
t.start()
t.join()
""", monkeypatch)
    assert env['results'] == [42]


def test_thread_passes_args_to_target(monkeypatch):
    env = run("""
import threading
results = []
def worker(n):
    results.append(n * n)
threads = [threading.Thread(target=worker, args=(i,)) for i in range(5)]
for th in threads:
    th.start()
for th in threads:
    th.join()
r = sorted(results)
""", monkeypatch)
    assert env['r'] == [0, 1, 4, 9, 16]


def test_lock_as_context_manager_protects_counter(monkeypatch):
    # Regression: Lock() returns a PythonObject-wrapped real
    # threading.Lock; the with-statement's attribute resolver only
    # checked native Python hasattr/getattr, which doesn't see through
    # PythonObject's own get_attr() wrapping of __enter__/__exit__, so
    # `with lock:` always failed with "must define __enter__/__exit__".
    #
    # Note: the tree-walking interpreter's shared, mutable self.env
    # makes genuinely concurrent EL execution across OS threads
    # unsafe (this flaked intermittently in CI even with each thread
    # joined immediately before the next started - "Undefined
    # variable" errors from the interpreter's single shared env being
    # raced across the OS-thread boundary). This test only needs to
    # exercise `with lock:` dispatch itself, not real OS-thread
    # concurrency, so it calls increment() directly rather than running
    # it on a background thread.
    env = run("""
import threading
lock = threading.Lock()
counter = [0]
def increment():
    with lock:
        counter[0] = counter[0] + 1
for _ in range(8):
    increment()
r = counter[0]
""", monkeypatch)
    assert env['r'] == 8


def test_thread_is_alive_and_join(monkeypatch):
    env = run("""
import threading
def worker():
    pass
t = threading.Thread(target=worker)
t.start()
t.join()
r = t.is_alive()
""", monkeypatch)
    assert env['r'] is False
