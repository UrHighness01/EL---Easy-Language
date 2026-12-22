"""Tests for pure EL bencode module (pure_stdlib/bencode.el)."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_encode_int(monkeypatch):
    env = run("import bencode\nr = bencode.encode(42)", monkeypatch)
    assert env["r"] == "i42e"

def test_encode_negative(monkeypatch):
    env = run("import bencode\nr = bencode.encode(-5)", monkeypatch)
    assert env["r"] == "i-5e"

def test_encode_zero(monkeypatch):
    env = run("import bencode\nr = bencode.encode(0)", monkeypatch)
    assert env["r"] == "i0e"

def test_encode_string(monkeypatch):
    env = run("import bencode\nr = bencode.encode(\"hello\")", monkeypatch)
    assert env["r"] == "5:hello"

def test_encode_empty_string(monkeypatch):
    env = run("import bencode\nr = bencode.encode(\"\")", monkeypatch)
    assert env["r"] == "0:"

def test_encode_list(monkeypatch):
    env = run("import bencode\nr = bencode.encode([\"a\", \"b\"])", monkeypatch)
    assert env["r"] == "l1:a1:be"

def test_encode_empty_list(monkeypatch):
    env = run("import bencode\nr = bencode.encode([])", monkeypatch)
    assert env["r"] == "le"

def test_encode_dict(monkeypatch):
    env = run("import bencode\nr = bencode.encode({\"k\": \"v\"})", monkeypatch)
    assert env["r"] == "d1:k1:ve"

def test_encode_empty_dict(monkeypatch):
    env = run("import bencode\nr = bencode.encode({})", monkeypatch)
    assert env["r"] == "de"

def test_decode_int(monkeypatch):
    env = run("import bencode\nr = bencode.decode(\"i42e\")", monkeypatch)
    assert env["r"] == 42

def test_decode_string(monkeypatch):
    env = run("import bencode\nr = bencode.decode(\"5:hello\")", monkeypatch)
    assert env["r"] == "hello"

def test_decode_list(monkeypatch):
    env = run("import bencode\nr = bencode.decode(\"l1:a1:be\")", monkeypatch)
    assert env["r"] == ["a", "b"]

def test_decode_dict(monkeypatch):
    env = run("import bencode\nr = bencode.decode(\"d1:k1:ve\")", monkeypatch)
    assert env["r"] == {"k": "v"}

def test_roundtrip_int(monkeypatch):
    env = run("import bencode\nr = bencode.decode(bencode.encode(42))", monkeypatch)
    assert env["r"] == 42

def test_roundtrip_string(monkeypatch):
    env = run("import bencode\nr = bencode.decode(bencode.encode(\"test\"))", monkeypatch)
    assert env["r"] == "test"

def test_roundtrip_list(monkeypatch):
    env = run("import bencode\nr = bencode.decode(bencode.encode([1, \"a\", 3]))", monkeypatch)
    assert len(env["r"]) == 3

def test_roundtrip_dict(monkeypatch):
    env = run("""import bencode
d = bencode.decode(bencode.encode({"a": 1, "b": "hi"}))
va = d["a"]
vb = d["b"]
""", monkeypatch)
    assert env["va"] == 1 and env["vb"] == "hi"

def test_dict_keys_are_sorted_in_encoded_output(monkeypatch):
    # The bencode spec requires dictionary keys to be sorted in the
    # encoded output - this is canonical, not cosmetic (e.g. BitTorrent
    # info-hash computation depends on byte-identical re-encoding).
    # encode() used to just iterate the dict in insertion order.
    env = run('import bencode\nr = bencode.encode({"zebra": 1, "apple": 2})', monkeypatch)
    assert env["r"] == "d5:applei2e5:zebrai1ee"
