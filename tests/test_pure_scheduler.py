"""Tests for pure EL scheduler module (pure_stdlib/scheduler.el).

Tests task creation, removal, clearing, and tick-based execution.
tick() uses time_now() for timing — we test with zero-interval tasks
to force immediate execution.
"""
from __future__ import annotations
import time
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


# ── create / count / clear ──

def test_create_empty(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
r = s.count()
""", monkeypatch)
    assert env["r"] == 0


def test_create_and_clear(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
s.add(f, 1.0, false)
s.clear()
r = s.count()
""", monkeypatch)
    assert env["r"] == 0


def test_count_after_add(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
s.add(f, 1.0, false)
r = s.count()
""", monkeypatch)
    assert env["r"] == 1


def test_count_multiple(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
s.add(f, 1.0, false)
s.add(f, 2.0, false)
s.add(f, 3.0, false)
r = s.count()
""", monkeypatch)
    assert env["r"] == 3


# ── add / remove ──

def test_add_and_remove(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
tid = s.add(f, 1.0, false)
s.remove(tid)
r = s.count()
""", monkeypatch)
    assert env["r"] == 0


def test_remove_nonexistent(monkeypatch):
    """Removing a non-existent task should not error."""
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
s.add(f, 1.0, false)
s.remove(999)
r = s.count()
""", monkeypatch)
    assert env["r"] == 1


def test_add_returns_unique_ids(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
def f():
    pass
t1 = s.add(f, 1.0, false)
t2 = s.add(f, 2.0, false)
t3 = s.add(f, 3.0, false)
all_unique = t1 != t2 and t2 != t3 and t1 != t3
""", monkeypatch)
    assert env["all_unique"] is True


# ── tick ──

def test_tick_executes_task(monkeypatch):
    """Tick with zero-interval task should execute it immediately."""
    env = run("""import scheduler
s = scheduler.create()
called = false
def fn():
    global called
    called = true
s.add(fn, 0.0, false)
s.tick()
""", monkeypatch)
    assert env["called"] is True


def test_tick_repeat_task(monkeypatch):
    """Repeating task should stay enabled after tick."""
    env = run("""import scheduler
s = scheduler.create()
count = 0
def fn():
    global count
    count = count + 1
s.add(fn, 0.0, true)
s.tick()
s.tick()
""", monkeypatch)
    # Two ticks, repeat=true, so count should be 2
    assert env["count"] == 2


def test_tick_non_repeat_disabled_after(monkeypatch):
    """Non-repeating task should not execute a second time."""
    env = run("""import scheduler
s = scheduler.create()
count = 0
def fn():
    global count
    count = count + 1
s.add(fn, 0.0, false)
s.tick()
s.tick()
""", monkeypatch)
    # Two ticks, repeat=false, first tick executes, second tick skips (enabled=false)
    assert env["count"] == 1


def test_tick_no_op_with_no_tasks(monkeypatch):
    """Tick on empty scheduler should not error."""
    env = run("""import scheduler
s = scheduler.create()
s.tick()
ok = true
""", monkeypatch)
    assert env["ok"] is True


@pytest.mark.xfail(reason="EL except e: catches UserExceptionEL but not RuntimeErrorEL (engine-level ZeroDivisionError)")
def test_tick_task_engine_error_does_not_crash(monkeypatch):
    """Engine-level error (1/0) propagates as RuntimeErrorEL — not catchable by bare except e:."""
    env = run("""import scheduler
s = scheduler.create()
def bad_fn():
    x = 1 / 0
s.add(bad_fn, 0.0, false)
s.tick()
survived = true
""", monkeypatch)
    assert env["survived"] is True


def test_tick_user_exception_caught(monkeypatch):
    """Explicit EL raise (UserExceptionEL) IS caught by except e:."""
    env = run("""import scheduler
s = scheduler.create()
def bad_fn():
    raise RuntimeError("boom")
s.add(bad_fn, 0.0, false)
s.tick()
survived = true
""", monkeypatch)
    assert env["survived"] is True


# ── Interval: tasks with non-zero interval should not trigger on first tick ──

def test_tick_interval_respected(monkeypatch):
    """Task with large interval should not execute on first tick."""
    env = run("""import scheduler
s = scheduler.create()
called = false
def fn():
    global called
    called = true
s.add(fn, 999.0, false)
s.tick()
""", monkeypatch)
    assert env["called"] is False


# ── Integration: add multiple, remove one, tick the rest ──

def test_mixed_ops(monkeypatch):
    env = run("""import scheduler
s = scheduler.create()
results = []
def a():
    global results
    results = append(results, \"a\")
def b():
    global results
    results = append(results, \"b\")
tid_a = s.add(a, 0.0, true)
tid_b = s.add(b, 0.0, false)
s.tick()
# a repeats, b is one-shot
s.remove(tid_a)
s.tick()
""", monkeypatch)
    # First tick: both a and b fire -> results = ["a", "b"]
    # Second tick: a is removed, b is disabled -> nothing fires
    assert env["results"] == ["a", "b"]
