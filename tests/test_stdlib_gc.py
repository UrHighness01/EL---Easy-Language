"""Regression test: EL had no `gc` module at all (import gc raised
"Module 'gc' not found") - added el/stdlib/gc.py as a thin FFI wrapper
around Python's real gc module.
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


def test_gc_collect_returns_int(monkeypatch):
    env = run("""
import gc
r = isinstance(gc.collect(), int)
""", monkeypatch)
    assert env["r"] is True


def test_gc_enable_disable_roundtrip(monkeypatch):
    env = run("""
import gc
was_enabled = gc.isenabled()
gc.disable()
r1 = gc.isenabled()
gc.enable()
r2 = gc.isenabled()
""", monkeypatch)
    assert env["r1"] is False
    assert env["r2"] is True


def test_gc_threshold_and_count(monkeypatch):
    env = run("""
import gc
r1 = len(gc.get_threshold())
r2 = len(gc.get_count())
""", monkeypatch)
    assert env["r1"] == 3
    assert env["r2"] == 3


def test_gc_is_tracked(monkeypatch):
    env = run("""
import gc
r = gc.is_tracked([1, 2, 3])
""", monkeypatch)
    assert env["r"] is True


def test_gc_debug_flags_exposed(monkeypatch):
    env = run("""
import gc
r = [gc.DEBUG_STATS, gc.DEBUG_COLLECTABLE, gc.DEBUG_SAVEALL]
""", monkeypatch)
    assert all(isinstance(v, int) for v in env["r"])
