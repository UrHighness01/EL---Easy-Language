"""Regression test: the errno module had no implementation at all
(neither pure EL nor FFI) - `import errno` failed outright."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_errno_constant_pure(monkeypatch):
    env = run("""
import errno
r = errno.ENOENT
""", monkeypatch, True)
    assert env["r"] == 2


def test_errno_constant_ffi(monkeypatch):
    env = run("""
import errno
r = errno.ENOENT
""", monkeypatch, False)
    assert env["r"] == 2


def test_errorcode_lookup_pure(monkeypatch):
    env = run("""
import errno
r = errno.errorcode[errno.ENOENT]
""", monkeypatch, True)
    assert env["r"] == "ENOENT"


def test_errorcode_lookup_ffi(monkeypatch):
    env = run("""
import errno
r = errno.errorcode[errno.ENOENT]
""", monkeypatch, False)
    assert env["r"] == "ENOENT"
