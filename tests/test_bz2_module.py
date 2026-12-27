"""Regression test: bz2 module had no implementation at all in EL."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_compress_decompress_roundtrip():
    env = run("""
import bz2
data = b"hello world hello world hello world"
compressed = bz2.compress(data)
r = bz2.decompress(compressed)
""")
    assert env["r"] == b"hello world hello world hello world"


def test_compressor_decompressor_roundtrip():
    env = run("""
import bz2
data = b"streamed data streamed data"
c = bz2.BZ2Compressor()
chunk = c.compress(data) + c.flush()
d = bz2.BZ2Decompressor()
r = d.decompress(chunk)
""")
    assert env["r"] == b"streamed data streamed data"
