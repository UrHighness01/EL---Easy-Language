"""Tests for time stdlib module."""
from __future__ import annotations
import time as _time
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_time_returns_float():
    env = run("""
import time
t = time.time()
""")
    assert isinstance(env["t"], float)
    assert env["t"] > 0


def test_sleep_advances_time():
    env = run("""
import time
t1 = time.time()
time.sleep(0.05)
t2 = time.time()
diff = t2 - t1
""")
    assert env["diff"] >= 0.04


def test_now_same_as_time():
    env = run("""
import time
t1 = time.time()
t2 = time.now()
diff = t2 - t1
""")
    assert abs(env["diff"]) < 0.1


def test_perf_counter():
    env = run("""
import time
t1 = time.perf_counter()
time.sleep(0.01)
t2 = time.perf_counter()
diff = t2 - t1
""")
    assert env["diff"] > 0


def test_monotonic():
    env = run("""
import time
t1 = time.monotonic()
time.sleep(0.01)
t2 = time.monotonic()
increasing = t2 > t1
""")
    assert env["increasing"] is True
