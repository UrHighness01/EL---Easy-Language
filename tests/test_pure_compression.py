"""Tests for pure EL compression module (compression.el) — RLE, LZW, Huffman."""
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


def test_rle_encode(monkeypatch):
    env = run("""
import compression
encoded = compression.rle_encode("aaabbbcc")
""", monkeypatch)
    # Returns "char,count,char,count,..." string
    assert env["encoded"] == "a,3,b,3,c,2"


def test_rle_roundtrip(monkeypatch):
    env = run("""
import compression
original = "aaabbbcc"
encoded = compression.rle_encode(original)
decoded = compression.rle_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == "aaabbbcc"


def test_lzw_roundtrip(monkeypatch):
    env = run("""
import compression
original = "TOBEORNOTTOBEORTOBEORNOT"
compressed = compression.lzw_compress(original)
decompressed = compression.lzw_decompress(compressed)
""", monkeypatch)
    assert env["decompressed"] == "TOBEORNOTTOBEORTOBEORNOT"


def test_calculate_frequencies(monkeypatch):
    env = run("""
import compression
freq = compression.calculate_frequencies("aabbc")
""", monkeypatch)
    assert env["freq"]["a"] == 2
    assert env["freq"]["b"] == 2
    assert env["freq"]["c"] == 1


def test_huffman_roundtrip(monkeypatch):
    env = run("""
import compression
data = "hello"
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)
encoded = compression.huffman_encode(data, tree)
decoded = compression.huffman_decode(encoded, tree)
""", monkeypatch)
    assert env["decoded"] == "hello"


def test_compression_ratio(monkeypatch):
    env = run("""
import compression
original = "aaaaaaaaaaaaaaaa"
compressed = compression.rle_encode(original)
ratio = compression.compression_ratio(len(original), len(compressed))
""", monkeypatch)
    # Should return a number
    assert isinstance(env["ratio"], (int, float))
