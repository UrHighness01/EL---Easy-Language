"""Regression test: isinstance() against several more stdlib FFI factory
functions raised "isinstance() arg 2 must be a class or tuple of
classes" - collections.Counter/OrderedDict/ChainMap, difflib.
SequenceMatcher/Differ, secrets.SystemRandom, and threading.Lock/Event/
Condition/Semaphore/BoundedSemaphore/Barrier are all plain EL function
factories, not the real type, so they need the same _python_type
tagging as this cycle's queue/argparse/ipaddress/graphlib/tempfile
fixes. threading.RLock is deliberately NOT tagged: real CPython's own
threading.RLock is itself a plain factory function (not a type), so
isinstance(x, threading.RLock) raises the same TypeError in real Python.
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


def test_isinstance_matches_collections_factories(monkeypatch):
    env = run("""
import collections
r = [
    isinstance(collections.Counter("aab"), collections.Counter),
    isinstance(collections.OrderedDict(), collections.OrderedDict),
    isinstance(collections.ChainMap({}, {}), collections.ChainMap),
]
""", monkeypatch)
    assert env["r"] == [True, True, True]


def test_isinstance_matches_difflib_factories(monkeypatch):
    env = run("""
import difflib
r = [
    isinstance(difflib.SequenceMatcher(null, "a", "b"), difflib.SequenceMatcher),
    isinstance(difflib.Differ(), difflib.Differ),
]
""", monkeypatch)
    assert env["r"] == [True, True]


def test_isinstance_matches_secrets_systemrandom(monkeypatch):
    env = run("""
import secrets
r = isinstance(secrets.SystemRandom(), secrets.SystemRandom)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_matches_threading_primitives(monkeypatch):
    # threading.Lock is excluded here: on Python < 3.13 it's a plain
    # factory function (builtin_function_or_method), not a real type,
    # even in real CPython - isinstance(threading.Lock(), threading.Lock)
    # only succeeds there from 3.13 on, so it's not something EL's
    # _python_type tagging can paper over on older interpreters. The
    # other primitives are real types on every version EL supports.
    env = run("""
import threading
r = [
    isinstance(threading.Event(), threading.Event),
    isinstance(threading.Condition(), threading.Condition),
    isinstance(threading.Semaphore(), threading.Semaphore),
    isinstance(threading.BoundedSemaphore(), threading.BoundedSemaphore),
    isinstance(threading.Barrier(2), threading.Barrier),
]
""", monkeypatch)
    assert env["r"] == [True, True, True, True, True]
