"""Regression test: contextlib.el had redirect_stdout but no
redirect_stderr - warnings.warn()'s stderr output couldn't be captured
the way real Python's contextlib.redirect_stderr allows."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_redirect_stderr_captures_warnings(monkeypatch):
    env = run("""
import contextlib
import warnings
import io

buf = io.StringIO()
with contextlib.redirect_stderr(buf):
    warnings.simplefilter("always")
    warnings.warn("careful!")

r = buf.getvalue()
""", monkeypatch)
    assert env["r"] == "UserWarning: careful!\n"


def test_redirect_stderr_restores_after_block(monkeypatch):
    env = run("""
import contextlib
import warnings
import io

buf = io.StringIO()
with contextlib.redirect_stderr(buf):
    pass

r = __current_stderr_redirect__()
""", monkeypatch)
    assert env["r"] is None
