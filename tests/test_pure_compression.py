"""Tests for pure EL compression module (pure_stdlib/compression.el).

Huffman coding, LZW compression, and run-length encoding — all pure EL.
"""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


# ==============================================================================
# calculate_frequencies
# ==============================================================================

def test_frequencies_basic(monkeypatch):
    env = run("""import compression
r = compression.calculate_frequencies("hello")
""", monkeypatch)
    assert env["r"]["h"] == 1
    assert env["r"]["e"] == 1
    assert env["r"]["l"] == 2
    assert env["r"]["o"] == 1


def test_frequencies_empty(monkeypatch):
    env = run("""import compression
r = compression.calculate_frequencies("")
""", monkeypatch)
    assert env["r"] == {}


def test_frequencies_single(monkeypatch):
    env = run("""import compression
r = compression.calculate_frequencies("z")
""", monkeypatch)
    assert env["r"]["z"] == 1


# ==============================================================================
# Huffman — build_tree, encode, decode
# ==============================================================================

def test_huffman_build_tree_single(monkeypatch):
    env = run("""import compression
tree = compression.huffman_build_tree({"a": 5})
r = tree["freq"]
""", monkeypatch)
    assert env["r"] == 5


def test_huffman_build_tree_empty(monkeypatch):
    env = run("""import compression
r = compression.huffman_build_tree({})
""", monkeypatch)
    assert env["r"] is None  # null


def test_huffman_roundtrip_simple(monkeypatch):
    env = run("""import compression
freq = compression.calculate_frequencies("aabbb")
tree = compression.huffman_build_tree(freq)
enc = compression.huffman_encode("aabbb", tree)
dec = compression.huffman_decode(enc, tree)
""", monkeypatch)
    assert env["dec"] == "aabbb"


def test_huffman_roundtrip_repetitive(monkeypatch):
    env = run("""import compression
freq = compression.calculate_frequencies("aaaaabbbbbcccccaaaaabbbbb")
tree = compression.huffman_build_tree(freq)
data = "aaaaabbbbbcccccaaaaabbbbb"
enc = compression.huffman_encode(data, tree)
dec = compression.huffman_decode(enc, tree)
""", monkeypatch)
    assert env["dec"] == env["data"]


def test_huffman_empty(monkeypatch):
    env = run("""import compression
r = compression.huffman_encode("", null)
""", monkeypatch)
    assert env["r"] == ""
    env = run("""import compression
r = compression.huffman_decode("", null)
""", monkeypatch)
    assert env["r"] == ""


def test_huffman_single_char_decode(monkeypatch):
    """Single-character tree — all bits decode to same char."""
    env = run("""import compression
tree = compression.huffman_build_tree({"x": 10})
enc = compression.huffman_encode("xxx", tree)
dec = compression.huffman_decode(enc, tree)
""", monkeypatch)
    assert env["dec"] == "xxx"


def test_huffman_encode_unknown_char_raises(monkeypatch):
    """huffman_encode() must not silently drop characters that have no
    code in the tree - doing so corrupts the data with no indication of
    the loss (e.g. encoding "aabbc" against a tree built only from
    {"a": 3, "b": 2} used to silently produce the code for "aabb",
    quietly dropping the trailing "c")."""
    with pytest.raises(Exception):
        run("""import compression
tree = compression.huffman_build_tree({"a": 3, "b": 2})
enc = compression.huffman_encode("aabbc", tree)
""", monkeypatch)


# ==============================================================================
# LZW — compress, decompress
# ==============================================================================

def test_lzw_roundtrip(monkeypatch):
    env = run("""import compression
data = "TOBEORNOTTOBEORTOBEORNOT"
comp = compression.lzw_compress(data)
dec = compression.lzw_decompress(comp)
""", monkeypatch)
    assert env["dec"] == env["data"]


def test_lzw_roundtrip_repeating(monkeypatch):
    env = run("""import compression
data = "aaaa"
comp = compression.lzw_compress(data)
dec = compression.lzw_decompress(comp)
""", monkeypatch)
    assert env["dec"] == "aaaa"


def test_lzw_roundtrip_short(monkeypatch):
    env = run("""import compression
data = "ABC"
comp = compression.lzw_compress(data)
dec = compression.lzw_decompress(comp)
""", monkeypatch)
    assert env["dec"] == "ABC"


def test_lzw_empty(monkeypatch):
    env = run("""import compression
r = compression.lzw_compress("")
""", monkeypatch)
    assert env["r"] == []
    env = run("""import compression
r = compression.lzw_decompress([])
""", monkeypatch)
    assert env["r"] == ""


def test_lzw_single_char(monkeypatch):
    env = run("""import compression
data = "A"
comp = compression.lzw_compress(data)
dec = compression.lzw_decompress(comp)
""", monkeypatch)
    assert env["dec"] == "A"


# ==============================================================================
# RLE — encode, decode
# ==============================================================================

def test_rle_roundtrip_repeating(monkeypatch):
    env = run("""import compression
data = "aaabbbcccaaa"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == "aaabbbcccaaa"


def test_rle_roundtrip_no_repeats(monkeypatch):
    env = run("""import compression
data = "abcdef"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == "abcdef"


def test_rle_roundtrip_all_same(monkeypatch):
    env = run("""import compression
data = "zzzzz"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == "zzzzz"


def test_rle_empty(monkeypatch):
    env = run("""import compression
r = compression.rle_encode("")
""", monkeypatch)
    assert env["r"] == ""
    env = run("""import compression
r = compression.rle_decode("")
""", monkeypatch)
    assert env["r"] == ""


def test_rle_single(monkeypatch):
    env = run("""import compression
data = "x"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == "x"


def test_rle_roundtrip_data_contains_comma(monkeypatch):
    # Regression: rle_encode used to emit the literal character before
    # the separator (e.g. "," + "," + "3" -> ",,3"), so data containing
    # "," itself corrupted the round-trip (split(",") produced empty
    # fields and int("") blew up in rle_decode). Characters are now
    # stored as codepoints, which are always purely numeric fields.
    env = run("""import compression
data = ",,,aaa,,bb"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == ",,,aaa,,bb"


def test_rle_roundtrip_only_commas(monkeypatch):
    env = run("""import compression
data = ",,,,,"
enc = compression.rle_encode(data)
dec = compression.rle_decode(enc)
""", monkeypatch)
    assert env["dec"] == ",,,,,"


# ==============================================================================
# compression_ratio
# ==============================================================================

def test_compression_ratio_basic(monkeypatch):
    env = run("""import compression
r = compression.compression_ratio(1000, 250)
""", monkeypatch)
    assert env["r"] == 4.0


def test_compression_ratio_zero(monkeypatch):
    env = run("""import compression
r = compression.compression_ratio(100, 0)
""", monkeypatch)
    assert env["r"] == 0.0


# ==============================================================================
# Cross-algorithm consistency — Huffman, LZW, RLE all work on same input
# ==============================================================================

def test_all_algorithms_on_sample(monkeypatch):
    env = run("""import compression
data = "aabccddee"
# All three should roundtrip successfully
freq = compression.calculate_frequencies(data)
tree = compression.huffman_build_tree(freq)
h_enc = compression.huffman_encode(data, tree)
h_dec = compression.huffman_decode(h_enc, tree)
l_comp = compression.lzw_compress(data)
l_dec = compression.lzw_decompress(l_comp)
r_enc = compression.rle_encode(data)
r_dec = compression.rle_decode(r_enc)
h_ok = h_dec == data
l_ok = l_dec == data
r_ok = r_dec == data
""", monkeypatch)
    assert env["h_ok"] is True
    assert env["l_ok"] is True
    assert env["r_ok"] is True
