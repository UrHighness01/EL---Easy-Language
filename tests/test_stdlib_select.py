"""Regression test: EL had no `select` module at all (import select
raised "Module 'select' not found") - added el/stdlib/select.py as a
thin FFI wrapper around Python's real select module.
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


def test_select_with_no_ready_descriptors(monkeypatch):
    env = run("""
import select
r, w, x = select.select([], [], [], 0)
r = [r, w, x]
""", monkeypatch)
    assert env["r"] == [[], [], []]


def test_select_exposes_poll_and_error(monkeypatch):
    env = run("""
import select
r = [hasattr(select, "select"), hasattr(select, "error"), hasattr(select, "poll")]
""", monkeypatch)
    assert env["r"] == [True, True, True]


def test_select_error_is_oserror_subclass(monkeypatch):
    env = run("""
import select
r = issubclass(select.error, OSError)
""", monkeypatch)
    assert env["r"] is True
