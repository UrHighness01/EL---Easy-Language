"""Regression test: sched module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_scheduler_runs_action_in_order(monkeypatch):
    env = run("""
import sched
import time

s = sched.scheduler(time.time, time.sleep)

log = []
def say(msg):
    log.append(msg)

s.enter(0.02, 2, say, ("second",))
s.enter(0.01, 1, say, ("first",))
s.run()
r = log
""", monkeypatch)
    assert env["r"] == ["first", "second"]


def test_scheduler_empty_and_cancel(monkeypatch):
    env = run("""
import sched
import time

s = sched.scheduler(time.time, time.sleep)

def noop():
    pass

before = s.empty()
ev = s.enter(10, 1, noop)
after_add = s.empty()
s.cancel(ev)
after_cancel = s.empty()
""", monkeypatch)
    assert env["before"] is True
    assert env["after_add"] is False
    assert env["after_cancel"] is True
