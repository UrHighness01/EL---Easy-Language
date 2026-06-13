"""Tests for pure EL msgpack module (msgpack.el) — encode/decode."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_integer_roundtrip(monkeypatch):
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode(42)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == 42


def test_string_roundtrip(monkeypatch):
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode("hello")
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == "hello"


def test_list_roundtrip(monkeypatch):
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode([1, 2, 3])
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == [1, 2, 3]


def test_null_roundtrip(monkeypatch):
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode(null)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] is None


def test_packb_unpackb(monkeypatch):
    env = run("""
import msgpack
data = [1, "two", 3]
packed = msgpack.msgpack_packb(data)
unpacked = msgpack.msgpack_unpackb(packed)
""", monkeypatch)
    assert env["unpacked"] == [1, "two", 3]


def test_boolean_roundtrip(monkeypatch):
    env = run("""
import msgpack
enc_t = msgpack.msgpack_encode(true)
enc_f = msgpack.msgpack_encode(false)
dec_t = msgpack.msgpack_decode(enc_t)
dec_f = msgpack.msgpack_decode(enc_f)
""", monkeypatch)
    assert env["dec_t"] is True
    assert env["dec_f"] is False
