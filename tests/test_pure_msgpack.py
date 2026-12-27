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


def test_float_roundtrip_preserves_numeric_type(monkeypatch):
    # msgpack_packb(1.5) used to encode the float's str() as a msgpack
    # *string* (wire-format marker 0xa3 "1.5") instead of a real float64
    # (0xcb + IEEE754 bytes), so decoding it back gave the string "1.5"
    # instead of the number 1.5, and any real msgpack implementation
    # reading EL's output would misread floats as text.
    env = run("""
import msgpack
packed = msgpack.msgpack_packb(1.5)
unpacked = msgpack.msgpack_unpackb(packed)
""", monkeypatch)
    assert env["unpacked"] == 1.5
    assert isinstance(env["unpacked"], float)


def test_float_wire_format_matches_real_msgpack(monkeypatch):
    # Expected bytes verified against the real `msgpack` Python package
    # (msgpack.packb(-2.25, use_bin_type=True)): float64 marker 0xcb
    # followed by the big-endian IEEE754 double for -2.25.
    env = run("""
import msgpack
packed = msgpack.msgpack_packb(-2.25)
""", monkeypatch)
    el_bytes = bytes(ord(c) for c in env["packed"])
    assert el_bytes == b"\xcb\xc0\x02\x00\x00\x00\x00\x00\x00"


def test_large_uint_roundtrip_not_wrapped(monkeypatch):
    # obj values above the uint32 max (4294967295) used to fall through to
    # the uint32 branch's "obj % 4294967296", silently wrapping a large
    # integer into a small, wrong uint32 value instead of encoding it as a
    # real uint64. 10_000_000_000 is comfortably above 2**32.
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode(10000000000)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == 10000000000
    el_bytes = bytes(ord(c) for c in env["encoded"])
    assert el_bytes[0] == 0xcf
    assert len(el_bytes) == 9


def test_large_negative_int_roundtrip_not_wrapped(monkeypatch):
    # obj values below the int32 min (-2147483648) used to fall through to
    # the uint32 branch too, producing a positive, unsigned-looking value
    # instead of a real int64 that preserves the sign.
    env = run("""
import msgpack
encoded = msgpack.msgpack_encode(-5000000000)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == -5000000000
    el_bytes = bytes(ord(c) for c in env["encoded"])
    assert el_bytes[0] == 0xd3
    assert len(el_bytes) == 9


def test_long_string_above_str16_limit_uses_str32(monkeypatch):
    # Strings longer than 65535 bytes used to still fall into the str16
    # branch, where "high = length // 256" exceeds 255 and overflows the
    # single length byte, producing a byte-corrupt, wrongly-sized header
    # instead of a real str32 (0xdb, 4-byte length).
    env = run("""
import msgpack
s = "x" * 70000
encoded = msgpack.msgpack_encode(s)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == "x" * 70000
    el_bytes = bytes(ord(c) for c in env["encoded"])
    assert el_bytes[0] == 0xdb
    length_from_header = (
        (el_bytes[1] << 24) | (el_bytes[2] << 16) | (el_bytes[3] << 8) | el_bytes[4]
    )
    assert length_from_header == 70000


def test_large_array_above_array16_limit_uses_array32(monkeypatch):
    # Lists with more than 65535 elements used to still fall into the
    # array16 branch and overflow its 2-byte header the same way str16 did.
    env = run("""
import msgpack
items = []
i = 0
while i < 70000:
    items.append(1)
    i = i + 1
encoded = msgpack.msgpack_encode(items)
decoded = msgpack.msgpack_decode(encoded)
""", monkeypatch)
    assert env["decoded"] == [1] * 70000
    el_bytes = bytes(ord(c) for c in env["encoded"])
    assert el_bytes[0] == 0xdd
