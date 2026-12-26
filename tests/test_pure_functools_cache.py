"""Regression test: functools.lru_cache/cache weren't implemented in the
pure EL stdlib at all - `@functools.lru_cache(maxsize=null)` crashed
with "Attribute 'lru_cache' not found".
"""
from __future__ import annotations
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


def test_lru_cache_memoizes_and_counts_calls(monkeypatch):
    env = run("""
import functools
calls = [0]

@functools.lru_cache(maxsize=null)
def fib(n):
    calls[0] += 1
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

result = fib(10)
call_count = calls[0]
""", monkeypatch)
    assert env["result"] == 55
    assert env["call_count"] == 11


def test_lru_cache_without_parens(monkeypatch):
    env = run("""
import functools

@functools.lru_cache
def square(n):
    return n * n

r1 = square(5)
info1 = square.cache_info()
hits1 = info1.hits
misses1 = info1.misses
r2 = square(5)
info2 = square.cache_info()
hits2 = info2.hits
misses2 = info2.misses
""", monkeypatch)
    assert env["r1"] == 25
    assert env["r2"] == 25
    assert env["hits1"] == 0 and env["misses1"] == 1
    assert env["hits2"] == 1 and env["misses2"] == 1


def test_cache_is_unbounded_alias(monkeypatch):
    env = run("""
import functools

@functools.cache
def cube(n):
    return n * n * n

r1 = cube(3)
r2 = cube(3)
""", monkeypatch)
    assert env["r1"] == 27
    assert env["r2"] == 27


def test_cache_clear_resets(monkeypatch):
    env = run("""
import functools

@functools.lru_cache(maxsize=null)
def f(n):
    return n + 1

f(1)
f.cache_clear()
info = f.cache_info()
currsize = info.currsize
""", monkeypatch)
    assert env["currsize"] == 0


def test_cache_info_reprs_as_namedtuple(monkeypatch):
    # Regression test: cache_info() returned a plain dict - real
    # Python's lru_cache.cache_info() returns a namedtuple, which reprs
    # as "CacheInfo(hits=.., misses=.., maxsize=.., currsize=..)" rather
    # than a dict's "{...}".
    env = run("""
import functools

@functools.lru_cache(maxsize=2)
def f(n):
    return n

f(1)
f(1)
f(2)
r = repr(f.cache_info())
""", monkeypatch)
    assert env["r"] == "CacheInfo(hits=1, misses=2, maxsize=2, currsize=2)"
