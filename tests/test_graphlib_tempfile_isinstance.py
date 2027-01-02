"""Regression test: isinstance(ts, graphlib.TopologicalSorter) and
isinstance(f, tempfile.NamedTemporaryFile) raised "isinstance() arg 2
must be a class or tuple of classes" - both are plain EL function
factories, not the real type, so they need the same _python_type
tagging el/stdlib/datetime.py's date/datetime already use (same fix
family as queue.Queue/argparse.ArgumentParser/ipaddress.IPv4Address
earlier this cycle).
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


def test_isinstance_matches_topological_sorter(monkeypatch):
    env = run("""
import graphlib
ts = graphlib.TopologicalSorter()
r = isinstance(ts, graphlib.TopologicalSorter)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_matches_named_temporary_file(monkeypatch):
    env = run("""
import tempfile
f = tempfile.NamedTemporaryFile()
r = isinstance(f, tempfile.NamedTemporaryFile)
f.close()
""", monkeypatch)
    assert env["r"] is True
