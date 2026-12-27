"""Regression test: locale module had no implementation at all.

locale.setlocale() mutates process-wide C locale state (not reset by
monkeypatch/env vars), which can otherwise leak into unrelated tests
in the same pytest process (e.g. subprocess output decoding elsewhere
picking a different default encoding) - every test here restores the
original locale afterward."""
from __future__ import annotations
import locale as _real_locale
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    saved = _real_locale.setlocale(_real_locale.LC_ALL)
    try:
        interp = Interpreter()
        interp.exec(Parser(Lexer(code).lex()).parse())
        return interp.env.values
    finally:
        _real_locale.setlocale(_real_locale.LC_ALL, saved)


def test_setlocale_and_constants(monkeypatch):
    env = run("""
import locale
r1 = locale.LC_ALL
r2 = locale.setlocale(locale.LC_ALL, "C")
""", monkeypatch)
    assert env["r1"] == 6
    assert env["r2"] == "C"


def test_atoi_atof(monkeypatch):
    env = run("""
import locale
locale.setlocale(locale.LC_ALL, "C")
r1 = locale.atoi("42")
r2 = locale.atof("3.14")
""", monkeypatch)
    assert env["r1"] == 42
    assert abs(env["r2"] - 3.14) < 1e-9


def test_error_exists(monkeypatch):
    env = run("""
import locale
r = locale.Error
""", monkeypatch)
    assert env["r"] is not None
