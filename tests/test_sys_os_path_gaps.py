"""Regression tests for stdlib gaps found probing sys/os:
- sys.maxsize was missing entirely ("Attribute 'maxsize' not found").
- os.path (a proper submodule, like Python's real os.path - not just
  the flattened os.join()/os.dirname()/etc. the top-level os module
  already exposed) didn't exist at all ("Attribute 'path' not found").
- os.linesep was missing entirely.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_sys_maxsize(monkeypatch):
    env = run("""
import sys
r = sys.maxsize > 0
""", monkeypatch)
    assert env["r"] is True


def test_sys_byteorder(monkeypatch):
    env = run("""
import sys
r = sys.byteorder
""", monkeypatch)
    assert env["r"] in ("little", "big")


def test_os_path_submodule_join(monkeypatch):
    env = run("""
import os
r = os.path.join("a", "b")
""", monkeypatch)
    assert env["r"] == "a/b"


def test_os_path_submodule_basename_dirname(monkeypatch):
    env = run("""
import os
b = os.path.basename("/a/b/c.txt")
d = os.path.dirname("/a/b/c.txt")
""", monkeypatch)
    assert env["b"] == "c.txt"
    assert env["d"] == "/a/b"


def test_os_flattened_join_still_works(monkeypatch):
    # The pre-existing flattened os.join() must be unaffected by adding
    # the os.path submodule alongside it.
    env = run("""
import os
r = os.join("a", "b")
""", monkeypatch)
    assert env["r"] == "a/b"


def test_os_linesep(monkeypatch):
    env = run("""
import os
r = os.linesep is not null
""", monkeypatch)
    assert env["r"] is True
