"""Regression test: isinstance(q, queue.Queue) and
isinstance(p, argparse.ArgumentParser) raised "isinstance() arg 2 must
be a class or tuple of classes" - Queue/LifoQueue/PriorityQueue/
SimpleQueue/ArgumentParser are plain EL function factories, not the
real type, so they need the same _python_type tagging el/stdlib/
datetime.py's date/datetime (and, in the same cycle,
el/stdlib/ipaddress.py's IPv4Address/...) already use.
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


def test_isinstance_matches_queue(monkeypatch):
    env = run("""
import queue
q = queue.Queue()
r = isinstance(q, queue.Queue)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_rejects_wrong_queue_type(monkeypatch):
    env = run("""
import queue
q = queue.Queue()
r = isinstance(q, queue.LifoQueue)
""", monkeypatch)
    assert env["r"] is False


def test_isinstance_matches_lifoqueue_and_simplequeue(monkeypatch):
    env = run("""
import queue
r = [
    isinstance(queue.LifoQueue(), queue.LifoQueue),
    isinstance(queue.SimpleQueue(), queue.SimpleQueue),
    isinstance(queue.PriorityQueue(), queue.PriorityQueue),
]
""", monkeypatch)
    assert env["r"] == [True, True, True]


def test_isinstance_matches_argument_parser(monkeypatch):
    env = run("""
import argparse
p = argparse.ArgumentParser()
r = isinstance(p, argparse.ArgumentParser)
""", monkeypatch)
    assert env["r"] is True
