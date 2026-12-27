"""Regression tests for small stdlib wrapper gaps: array.typecodes,
secrets.DEFAULT_ENTROPY, and string.Formatter (both pure and FFI)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_array_typecodes(monkeypatch):
    env = run("""
import array
r = array.typecodes
""", monkeypatch, False)
    assert "b" in env["r"] and "d" in env["r"]


def test_secrets_default_entropy(monkeypatch):
    env = run("""
import secrets
r = secrets.DEFAULT_ENTROPY
""", monkeypatch, False)
    assert isinstance(env["r"], int) and env["r"] > 0


def test_string_formatter_format_pure(monkeypatch):
    env = run("""
import string
f = string.Formatter()
r = f.format("{0} and {1}", "a", "b")
""", monkeypatch, True)
    assert env["r"] == "a and b"


def test_string_formatter_format_ffi(monkeypatch):
    env = run("""
import string
f = string.Formatter()
r = f.format("{0} and {1}", "a", "b")
""", monkeypatch, False)
    assert env["r"] == "a and b"


def test_string_formatter_convert_field_pure(monkeypatch):
    env = run("""
import string
f = string.Formatter()
r = f.convert_field(5, "s")
""", monkeypatch, True)
    assert env["r"] == "5"
