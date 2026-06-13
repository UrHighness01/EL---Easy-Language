"""Tests for pure EL struct module (struct.el) — pack/unpack binary data."""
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


def test_calcsize_byte(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("B")
""", monkeypatch)
    assert env["s"] == 1


def test_calcsize_int(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("I")
""", monkeypatch)
    assert env["s"] == 4


def test_pack_unpack_byte(monkeypatch):
    env = run("""
import struct
packed = struct.pack("B", 255)
result = struct.unpack("B", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 255


def test_pack_unpack_short(monkeypatch):
    env = run("""
import struct
packed = struct.pack("H", 1000)
result = struct.unpack("H", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 1000


def test_pack_unpack_multiple(monkeypatch):
    env = run("""
import struct
packed = struct.pack("BH", 5, 300)
result = struct.unpack("BH", packed)
b = result[0]
h = result[1]
""", monkeypatch)
    assert env["b"] == 5
    assert env["h"] == 300
