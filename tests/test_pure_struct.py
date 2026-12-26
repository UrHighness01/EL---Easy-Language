"""Comprehensive tests for pure EL struct module (struct.el).

Covers every format character, byte order, count prefix, and edge case.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser
import pytest


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ============================================================================
# CALCSIZE
# ============================================================================

def test_calcsize_byte(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("B")
""", monkeypatch)
    assert env["s"] == 1


def test_calcsize_short(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("H")
""", monkeypatch)
    assert env["s"] == 2


def test_calcsize_int(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("I")
""", monkeypatch)
    assert env["s"] == 4


def test_calcsize_float(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("f")
""", monkeypatch)
    assert env["s"] == 4


def test_calcsize_double(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("d")
""", monkeypatch)
    assert env["s"] == 8


def test_calcsize_multi(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("BHI")
""", monkeypatch)
    assert env["s"] == 1 + 2 + 4


def test_calcsize_count_prefix(monkeypatch):
    env = run("""
import struct
s = struct.calcsize("3I")
""", monkeypatch)
    assert env["s"] == 12  # 3 * 4


# ============================================================================
# UNSIGNED BYTE (B)
# ============================================================================

def test_pack_unpack_byte_zero(monkeypatch):
    env = run("""
import struct
packed = struct.pack("B", 0)
result = struct.unpack("B", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0


def test_pack_unpack_byte_max(monkeypatch):
    env = run("""
import struct
packed = struct.pack("B", 255)
result = struct.unpack("B", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 255


def test_pack_unpack_byte_overflow(monkeypatch):
    env = run("""
import struct
packed = struct.pack("B", 256)
result = struct.unpack("B", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0  # 256 % 256 = 0


# ============================================================================
# SIGNED BYTE (b)
# ============================================================================

def test_pack_unpack_signed_byte_zero(monkeypatch):
    env = run("""
import struct
packed = struct.pack("b", 0)
result = struct.unpack("b", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0


def test_pack_unpack_signed_byte_positive(monkeypatch):
    env = run("""
import struct
packed = struct.pack("b", 127)
result = struct.unpack("b", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 127


def test_pack_unpack_signed_byte_negative(monkeypatch):
    env = run("""
import struct
packed = struct.pack("b", -128)
result = struct.unpack("b", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == -128


# ============================================================================
# UNSIGNED SHORT (H)
# ============================================================================

def test_pack_unpack_short_max(monkeypatch):
    env = run("""
import struct
packed = struct.pack("H", 65535)
result = struct.unpack("H", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 65535


def test_pack_unpack_short_overflow(monkeypatch):
    env = run("""
import struct
packed = struct.pack("H", 65536)
result = struct.unpack("H", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0  # 65536 % 65536 = 0


# ============================================================================
# SIGNED SHORT (h)
# ============================================================================

def test_pack_unpack_signed_short_positive(monkeypatch):
    env = run("""
import struct
packed = struct.pack("h", 32767)
result = struct.unpack("h", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 32767


def test_pack_unpack_signed_short_negative(monkeypatch):
    env = run("""
import struct
packed = struct.pack("h", -32768)
result = struct.unpack("h", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == -32768


# ============================================================================
# UNSIGNED INT (I)
# ============================================================================

def test_pack_unpack_uint_zero(monkeypatch):
    env = run("""
import struct
packed = struct.pack("I", 0)
result = struct.unpack("I", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0


def test_pack_unpack_uint_max(monkeypatch):
    env = run("""
import struct
packed = struct.pack("I", 4294967295)
result = struct.unpack("I", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 4294967295


# ============================================================================
# SIGNED INT (i)
# ============================================================================

def test_pack_unpack_sint_positive(monkeypatch):
    env = run("""
import struct
packed = struct.pack("i", 2147483647)
result = struct.unpack("i", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 2147483647


def test_pack_unpack_sint_negative(monkeypatch):
    env = run("""
import struct
packed = struct.pack("i", -2147483648)
result = struct.unpack("i", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == -2147483648


# ============================================================================
# FLOAT (f)
# ============================================================================

def test_pack_unpack_float_zero(monkeypatch):
    env = run("""
import struct
packed = struct.pack("f", 0.0)
result = struct.unpack("f", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0.0


def test_pack_unpack_float_one(monkeypatch):
    env = run("""
import struct
packed = struct.pack("f", 1.0)
result = struct.unpack("f", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 1.0


def test_pack_unpack_float_negative(monkeypatch):
    env = run("""
import struct
packed = struct.pack("f", -1.5)
result = struct.unpack("f", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == -1.5


# ============================================================================
# DOUBLE (d)
# ============================================================================

def test_pack_unpack_double_zero(monkeypatch):
    env = run("""
import struct
packed = struct.pack("d", 0.0)
result = struct.unpack("d", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 0.0


def test_pack_unpack_double_one(monkeypatch):
    env = run("""
import struct
packed = struct.pack("d", 1.0)
result = struct.unpack("d", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 1.0


def test_pack_unpack_double_negative(monkeypatch):
    env = run("""
import struct
packed = struct.pack("d", -2.5)
result = struct.unpack("d", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == -2.5


def test_pack_unpack_double_pi(monkeypatch):
    env = run("""
import struct
packed = struct.pack("d", 3.1415926535)
result = struct.unpack("d", packed)
v = result[0]
""", monkeypatch)
    # Double precision should be accurate to ~1e-11
    assert abs(env["v"] - 3.1415926535) < 1e-10


# ============================================================================
# PAD BYTE (x)
# ============================================================================

def test_pack_unpack_with_padding(monkeypatch):
    env = run("""
import struct
packed = struct.pack("xBx", 65, 66)
result = struct.unpack("xBx", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == 65


# ============================================================================
# MULTIPLE FORMAT CHARS
# ============================================================================

def test_pack_unpack_bhi(monkeypatch):
    env = run("""
import struct
packed = struct.pack("BHI", 1, 2, 3)
result = struct.unpack("BHI", packed)
b = result[0]
h = result[1]
i = result[2]
""", monkeypatch)
    assert env["b"] == 1
    assert env["h"] == 2
    assert env["i"] == 3


# ============================================================================
# STRING (s)
# ============================================================================

def test_pack_unpack_string(monkeypatch):
    env = run("""
import struct
packed = struct.pack("4s", "test")
result = struct.unpack("4s", packed)
v = result[0]
""", monkeypatch)
    assert env["v"] == "test"


# ============================================================================
# BYTE ORDER — little-endian
# ============================================================================

def test_pack_unpack_little_endian_short(monkeypatch):
    env = run("""
import struct
packed = struct.pack("<H", 256)
# Little-endian: 256 = 0x0100 -> bytes: 0x00, 0x01 - packed is real
# bytes (regression test: used to be a str simulating bytes via chr()),
# so indexing it gives an int directly, same as real Python.
b0 = packed[0]
b1 = packed[1]
""", monkeypatch)
    assert env["b0"] == 0  # LSB first
    assert env["b1"] == 1  # MSB second


def test_pack_unpack_big_endian_short(monkeypatch):
    env = run("""
import struct
packed = struct.pack(">H", 256)
# Big-endian: 256 = 0x0100 -> bytes: 0x01, 0x00
b0 = packed[0]
b1 = packed[1]
""", monkeypatch)
    assert env["b0"] == 1  # MSB first
    assert env["b1"] == 0  # LSB second


def test_pack_returns_real_bytes(monkeypatch):
    # Regression test: pack() returned a plain str simulating bytes via
    # chr() internally, which leaked out as the actual return type -
    # print()/repr() of a packed value showed raw/invisible characters
    # instead of a proper b'\\x01\\x00'-style bytes literal.
    env = run("""
import struct
packed = struct.pack(">H", 256)
type_name = type(packed)
r = repr(packed)
""", monkeypatch)
    assert env["type_name"] == "bytes"
    assert env["r"] == "b'\\x01\\x00'"


# ============================================================================
# COUNT PREFIXES
# ============================================================================

def test_pack_unpack_count_prefix_short(monkeypatch):
    env = run("""
import struct
packed = struct.pack("2H", 10, 20)
result = struct.unpack("2H", packed)
a = result[0]
b = result[1]
""", monkeypatch)
    assert env["a"] == 10
    assert env["b"] == 20


# ============================================================================
# ROUNDTRIP — pack then unpack produces original values
# ============================================================================

def test_roundtrip_mixed_types(monkeypatch):
    env = run("""
import struct
packed = struct.pack("bBhHiIfd", -1, 255, -2, 65535, -3, 1000, 3.14, 6.28)
result = struct.unpack("bBhHiIfd", packed)
""", monkeypatch)
    r = env["result"]
    assert r[0] == -1
    assert r[1] == 255
    assert r[2] == -2
    assert r[3] == 65535
    assert r[4] == -3
    assert r[5] == 1000
    assert abs(r[6] - 3.14) < 0.01
    assert abs(r[7] - 6.28) < 0.01


def test_pack_into_unpack_from_and_error(monkeypatch):
    """pack_into/unpack_from (and struct.error) were missing from the
    pure struct overlay even though the FFI struct wrapper exposes
    them."""
    env = run("""
import struct
buf = bytearray(4)
res = struct.pack_into("!H", buf, 1, 258)
vals = struct.unpack_from("!H", bytes(buf), 1)
has_error = hasattr(struct, "error")
""", monkeypatch)
    assert env["res"] is None
    assert list(env["buf"]) == [0, 1, 2, 0]
    assert env["vals"] == (258,)
    assert env["has_error"] is True


def test_struct_class_and_iter_unpack(monkeypatch):
    """struct.Struct and struct.iter_unpack were missing from the pure
    struct overlay ("Attribute 'Struct' not found")."""
    env = run("""
import struct
s = struct.Struct("!H")
s_size = s.size
packed = s.pack(1)
unpacked = s.unpack(b"\\x00\\x01")
vals = struct.iter_unpack("!H", b"\\x00\\x01\\x00\\x02")
""", monkeypatch)
    assert env["s_size"] == 2
    assert env["packed"] == b"\x00\x01"
    assert env["unpacked"] == (1,)
    assert env["vals"] == [(1,), (2,)]
