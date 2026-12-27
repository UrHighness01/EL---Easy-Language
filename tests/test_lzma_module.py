"""Regression test: the lzma module had no implementation at all
(neither pure nor FFI) - "Module 'lzma' not found" on import."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_compress_decompress_roundtrip(monkeypatch):
    env = run("""
import lzma
data = lzma.compress(b"hello world hello world")
r = lzma.decompress(data)
""", monkeypatch)
    assert env["r"] == b"hello world hello world"


def test_constants_and_is_check_supported(monkeypatch):
    env = run("""
import lzma
r1 = lzma.FORMAT_XZ
r2 = lzma.is_check_supported(lzma.CHECK_CRC32)
""", monkeypatch)
    assert isinstance(env["r1"], int)
    assert env["r2"] is True


def test_lzmafile_class_exists(monkeypatch):
    env = run("""
import lzma
r = lzma.LZMAFile
""", monkeypatch)
    assert env["r"] is not None
