"""Regression test: EL had no `timeit` module at all (import timeit
raised "Module 'timeit' not found"). Added el/stdlib/timeit.py, which
also wraps an EL callable `stmt`/`setup` argument so it can actually run
through timeit's machinery - timeit calls it bare with zero arguments,
but EL's Function/BuiltinFunction/... take an (interp, args) calling
convention instead, the same problem el/stdlib/atexit.py solves for
register().
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_timeit_with_string_statement(monkeypatch):
    env = run("""
import timeit
t = timeit.timeit("1 + 1", number=1000)
r = t >= 0
""", monkeypatch)
    assert env["r"] is True


def test_timeit_with_el_callable(monkeypatch):
    env = run("""
import timeit
calls = [0]
def f():
    calls[0] += 1
    return 1 + 1
t = timeit.timeit(f, number=50)
r = [t >= 0, calls[0]]
""", monkeypatch)
    assert env["r"][0] is True
    assert env["r"][1] == 50


def test_repeat_returns_one_time_per_repeat(monkeypatch):
    env = run("""
import timeit
r = timeit.repeat("1 + 1", number=100, repeat=3)
r2 = len(r)
""", monkeypatch)
    assert env["r2"] == 3


def test_default_timer_is_monotonic(monkeypatch):
    env = run("""
import timeit
a = timeit.default_timer()
b = timeit.default_timer()
r = b >= a
""", monkeypatch)
    assert env["r"] is True
