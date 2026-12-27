"""Regression test: codecs module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_encode_decode_roundtrip():
    env = run("""
import codecs
encoded = codecs.encode("hello", "utf-8")
decoded = codecs.decode(encoded, "utf-8")
""")
    assert env["encoded"] == b"hello"
    assert env["decoded"] == "hello"


def test_bom_constant():
    env = run("""
import codecs
r = codecs.BOM_UTF8
""")
    assert env["r"] == b"\xef\xbb\xbf"


def test_getencoder():
    env = run("""
import codecs
enc = codecs.getencoder("utf-8")
r = enc("hi")[0]
""")
    assert env["r"] == b"hi"
