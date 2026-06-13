"""Tests for pure EL encoding module (encoding.el) — base64/hex/url."""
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


def test_hex_encode_decode(monkeypatch):
    env = run("""
import encoding
encoded = encoding.hex_encode("hello")
decoded = encoding.hex_decode(encoded)
""", monkeypatch)
    assert env["encoded"] == "68656c6c6f"
    assert env["decoded"] == "hello"


def test_base64_roundtrip(monkeypatch):
    env = run("""
import encoding
enc = encoding.base64_encode("Hello World")
dec = encoding.base64_decode(enc)
""", monkeypatch)
    assert env["dec"] == "Hello World"


def test_base64_known(monkeypatch):
    env = run("""
import encoding
enc = encoding.base64_encode("Man")
""", monkeypatch)
    assert env["enc"] == "TWFu"


def test_url_encode_decode(monkeypatch):
    env = run("""
import encoding
enc = encoding.url_encode("hello world")
dec = encoding.url_decode(enc)
""", monkeypatch)
    assert "+" in env["enc"] or "%20" in env["enc"]
    assert env["dec"] == "hello world"


def test_url_encode_special(monkeypatch):
    env = run("""
import encoding
enc = encoding.url_encode("a=1&b=2")
""", monkeypatch)
    assert "=" not in env["enc"] or "%" in env["enc"]


def test_hex_encode_empty(monkeypatch):
    env = run("""
import encoding
result = encoding.hex_encode("")
""", monkeypatch)
    assert env["result"] == ""


def test_base32_roundtrip(monkeypatch):
    env = run("""
import encoding
enc = encoding.base32_encode("hello")
dec = encoding.base32_decode(enc)
""", monkeypatch)
    assert env["dec"] == "hello"
