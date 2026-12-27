"""Tests for the pure EL binascii module (pure_stdlib/binascii.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_hexlify(monkeypatch):
    env = run("""
import binascii
r = binascii.hexlify(b"hello")
""", monkeypatch)
    assert env["r"] == b"68656c6c6f"


def test_hexlify_with_sep(monkeypatch):
    env = run("""
import binascii
r = binascii.hexlify(b"hello", sep=" ")
""", monkeypatch)
    assert env["r"] == b"68 65 6c 6c 6f"


def test_hexlify_with_bytes_sep(monkeypatch):
    # Real Python's binascii.hexlify accepts a bytes separator too, not
    # just str - the EL version crashed on sep.join(parts) when sep was
    # bytes (join() of a list of str elements), since parts are always
    # plain str. It must decode a bytes sep to str before joining.
    env = run("""
import binascii
r = binascii.hexlify(b"hello", sep=b"-")
""", monkeypatch)
    assert env["r"] == b"68-65-6c-6c-6f"


def test_unhexlify(monkeypatch):
    env = run("""
import binascii
r = binascii.unhexlify("68656c6c6f")
""", monkeypatch)
    assert env["r"] == b"hello"


def test_b2a_hex_a2b_hex_aliases(monkeypatch):
    env = run("""
import binascii
r1 = binascii.b2a_hex(b"hi")
r2 = binascii.a2b_hex("6869")
""", monkeypatch)
    assert env["r1"] == b"6869"
    assert env["r2"] == b"hi"


def test_crc32_matches_real_python(monkeypatch):
    # Verified against real Python's binascii.crc32(b"hello") == 907060870.
    env = run("""
import binascii
r = binascii.crc32(b"hello")
r_empty = binascii.crc32(b"")
""", monkeypatch)
    assert env["r"] == 907060870
    assert env["r_empty"] == 0
