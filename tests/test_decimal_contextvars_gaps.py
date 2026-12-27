"""Regression tests: decimal wrapper was missing most exception classes
and module constants; contextvars.el's Context class existed internally
but wasn't exported as 'Context'."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_decimal_exception_classes(monkeypatch):
    env = run("""
import decimal
r1 = decimal.DivisionImpossible
r2 = decimal.Inexact
r3 = decimal.MAX_PREC
""", monkeypatch, False)
    assert env["r1"] is not None
    assert env["r2"] is not None
    assert env["r3"] > 0


def test_decimal_default_context(monkeypatch):
    env = run("""
import decimal
r = decimal.DefaultContext
""", monkeypatch, False)
    assert env["r"] is not None


def test_contextvars_context_exported(monkeypatch):
    env = run("""
import contextvars
ctx = contextvars.copy_context()
is_ctx = isinstance(ctx, contextvars.Context)
""", monkeypatch, True)
    assert env["is_ctx"] is True
