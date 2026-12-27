"""Regression test: multiprocessing module had no implementation at
all (neither pure nor FFI) - `import multiprocessing` failed with
"Module 'multiprocessing' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_cpu_count_and_current_process():
    env = run("""
import multiprocessing
r1 = multiprocessing.cpu_count()
r2 = multiprocessing.current_process().name
""")
    assert env["r1"] > 0
    assert env["r2"] == "MainProcess"


def test_queue_put_get():
    env = run("""
import multiprocessing
q = multiprocessing.Queue()
q.put(42)
r = q.get()
""")
    assert env["r"] == 42


def test_lock_acquire_release():
    env = run("""
import multiprocessing
lock = multiprocessing.Lock()
r = lock.acquire()
lock.release()
""")
    assert env["r"] is True


def test_error_classes_present():
    env = run("""
import multiprocessing
r1 = multiprocessing.ProcessError
r2 = multiprocessing.TimeoutError
""")
    assert env["r1"] is not None
    assert env["r2"] is not None
