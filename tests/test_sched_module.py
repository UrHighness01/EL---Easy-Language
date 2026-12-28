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


def test_scheduler_forwards_kwargs_to_el_action(monkeypatch):
    # Regression test: enter()/enterabs() kwargs were dropped because the
    # EL-callable adapter tried action(interp, args, kwargs) then fell back
    # to action(interp, args) on TypeError - and the 3-arg form always
    # raised for functions without a trailing kwargs parameter.
    env = run("""
import sched

s = sched.scheduler(lambda: 0, lambda d: null)
log = []
def act(a, sep="x", flag=false, **kw):
    log.append([a, sep, flag, kw])

s.enter(0, 1, act, ("A",), {"sep": "Y", "flag": true, "extra": 3})
s.enterabs(0, 0, act, ("B",), {"sep": "Z"})
s.run()
r = log
""", monkeypatch)
    assert env["r"] == [
        ["B", "Z", False, {}],
        ["A", "Y", True, {"extra": 3}],
    ]


def test_scheduler_forwards_kwargs_to_builtin_action(monkeypatch, capsys):
    run("""
import sched

s = sched.scheduler(lambda: 0, lambda d: null)
s.enter(0, 1, print, ("hello", "world"), {"sep": "-", "end": "!"})
s.run()
""", monkeypatch)
    assert capsys.readouterr().out == "hello-world!"


def test_scheduler_forwards_kwargs_to_python_function_action(monkeypatch):
    # json.dumps is an FFI PythonFunction; its kwargs must be forwarded
    # through EL's native invoke path (an unknown kwarg raises TypeError
    # rather than being silently dropped, and valid ones reach the call).
    env = run("""
import sched
import json

s = sched.scheduler(lambda: 0, lambda d: null)
log = []
s.enter(0, 1, json.dumps, ({"a": 1, "b": 2},), {"sort_keys": true})
s.run()
log.append("valid-ok")

s.enter(0, 1, json.dumps, ({"a": 1},), {"bogus": 1})
try:
    s.run()
    log.append("no-error")
except TypeError:
    log.append("TypeError")
r = log
""", monkeypatch)
    assert env["r"] == ["valid-ok", "TypeError"]
