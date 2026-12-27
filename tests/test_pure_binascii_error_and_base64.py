"""Regression test: binascii.el lacked Error/Incomplete and
a2b_base64/b2a_base64 - binascii's own base64 primitives, distinct
from the base64 module's wrappers around them."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_error_alias_catches_bad_hex(monkeypatch):
    env = run("""
import binascii
caught = false
try:
    binascii.unhexlify("zz")
except binascii.Error:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_base64_roundtrip(monkeypatch):
    env = run("""
import binascii
encoded = binascii.b2a_base64(b"hello")
decoded = binascii.a2b_base64(encoded)
""", monkeypatch)
    assert env["encoded"] == b"aGVsbG8=\n"
    assert env["decoded"] == b"hello"


def test_base64_no_newline(monkeypatch):
    env = run("""
import binascii
r = binascii.b2a_base64(b"hi", false)
""", monkeypatch)
    assert env["r"] == b"aGk="
