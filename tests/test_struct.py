"""Tests for struct binary packing/unpacking module."""
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_code(code):
    """Helper to run EL code and return environment."""
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()

    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ============================================================================
# BASIC PACK/UNPACK TESTS
# ============================================================================

def test_pack_single_byte():
    """Test packing a single signed byte."""
    code = """
import struct

result = struct.pack("b", 42)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 1
    assert result[0] == 42


def test_pack_unsigned_byte():
    """Test packing unsigned byte."""
    code = """
import struct

result = struct.pack("B", 200)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 1
    assert result[0] == 200


def test_pack_negative_byte():
    """Test packing negative signed byte."""
    code = """
import struct

data = struct.pack("b", -1)
result = struct.unpack("b", data)
"""
    env = run_code(code)
    assert env["result"][0] == -1


def test_unpack_single_byte():
    """Test unpacking a single signed byte."""
    code = """
import struct

data = struct.pack("b", 42)
result = struct.unpack("b", data)
"""
    env = run_code(code)
    assert env["result"][0] == 42


# ============================================================================
# SHORT (2-BYTE) TESTS
# ============================================================================

def test_pack_short_little_endian():
    """Test packing short in little-endian."""
    code = """
import struct

result = struct.pack("<h", 258)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 2
    assert result[0] == 2  # Low byte
    assert result[1] == 1  # High byte


def test_pack_short_big_endian():
    """Test packing short in big-endian."""
    code = """
import struct

result = struct.pack(">h", 258)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 2
    assert result[0] == 1  # High byte
    assert result[1] == 2  # Low byte


def test_unpack_short_little_endian():
    """Test unpacking short in little-endian."""
    code = """
import struct

data = struct.pack("<h", 258)
result = struct.unpack("<h", data)
"""
    env = run_code(code)
    assert env["result"][0] == 258


def test_unpack_short_big_endian():
    """Test unpacking short in big-endian."""
    code = """
import struct

data = struct.pack(">h", 258)
result = struct.unpack(">h", data)
"""
    env = run_code(code)
    assert env["result"][0] == 258


def test_pack_negative_short():
    """Test packing negative short."""
    code = """
import struct

data = struct.pack("<h", -1)
result = struct.unpack("<h", data)
"""
    env = run_code(code)
    assert env["result"][0] == -1


# ============================================================================
# INT (4-BYTE) TESTS
# ============================================================================

def test_pack_int_little_endian():
    """Test packing int in little-endian."""
    code = """
import struct

result = struct.pack("<i", 16909060)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 4
    assert result[0] == 4
    assert result[1] == 3
    assert result[2] == 2
    assert result[3] == 1


def test_pack_int_big_endian():
    """Test packing int in big-endian."""
    code = """
import struct

result = struct.pack(">i", 16909060)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 4
    assert result[0] == 1
    assert result[1] == 2
    assert result[2] == 3
    assert result[3] == 4


def test_unpack_int_little_endian():
    """Test unpacking int in little-endian."""
    code = """
import struct

data = struct.pack("<i", 16909060)
result = struct.unpack("<i", data)
"""
    env = run_code(code)
    assert env["result"][0] == 16909060


def test_unpack_int_big_endian():
    """Test unpacking int in big-endian."""
    code = """
import struct

data = struct.pack(">i", 16909060)
result = struct.unpack(">i", data)
"""
    env = run_code(code)
    assert env["result"][0] == 16909060


def test_pack_negative_int():
    """Test packing negative int."""
    code = """
import struct

data = struct.pack("<i", -1)
result = struct.unpack("<i", data)
"""
    env = run_code(code)
    assert env["result"][0] == -1


# ============================================================================
# FLOAT TESTS
# ============================================================================

def test_pack_float_zero():
    """Test packing float zero."""
    code = """
import struct

data = struct.pack("<f", 0.0)
result = struct.unpack("<f", data)
"""
    env = run_code(code)
    assert abs(env["result"][0] - 0.0) < 0.001


def test_pack_float_one():
    """Test packing float one."""
    code = """
import struct

data = struct.pack("<f", 1.0)
result = struct.unpack("<f", data)
"""
    env = run_code(code)
    assert abs(env["result"][0] - 1.0) < 0.001


def test_pack_float_negative():
    """Test packing negative float."""
    code = """
import struct

data = struct.pack("<f", -1.0)
result = struct.unpack("<f", data)
"""
    env = run_code(code)
    assert abs(env["result"][0] - (-1.0)) < 0.001


def test_pack_float_pi():
    """Test packing float (pi approximation)."""
    code = """
import struct

data = struct.pack("<f", 3.14)
result = struct.unpack("<f", data)
"""
    env = run_code(code)
    # IEEE 754 float precision is limited
    assert abs(env["result"][0] - 3.14) < 0.01


# ============================================================================
# STRING TESTS
# ============================================================================

def test_pack_string():
    """Test packing fixed-size string."""
    code = """
import struct

result = struct.pack("4s", "test")
"""
    env = run_code(code)
    assert env["result"] == b"test"


def test_pack_string_shorter():
    """Test packing string shorter than format (should pad)."""
    code = """
import struct

result = struct.pack("6s", "test")
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 6
    # First 4 chars should be "test"
    assert result[:4] == b"test"


def test_unpack_string():
    """Test unpacking fixed-size string."""
    code = """
import struct

data = struct.pack("4s", "test")
result = struct.unpack("4s", data)
"""
    env = run_code(code)
    assert env["result"][0] == "test"


# ============================================================================
# PADDING TESTS
# ============================================================================

def test_pack_with_padding():
    """Test packing with padding byte."""
    code = """
import struct

result = struct.pack("bxb", 1, 2)
"""
    env = run_code(code)
    result = env["result"]
    assert len(result) == 3
    assert result[0] == 1
    assert result[1] == 0  # Padding
    assert result[2] == 2


def test_unpack_with_padding():
    """Test unpacking with padding byte."""
    code = """
import struct

data = struct.pack("bxb", 1, 2)
result = struct.unpack("bxb", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 1
    assert result[1] == 2


# ============================================================================
# MULTIPLE VALUES TESTS
# ============================================================================

def test_pack_multiple_bytes():
    """Test packing multiple bytes."""
    code = """
import struct

data = struct.pack("bbb", 1, 2, 3)
result = struct.unpack("bbb", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 1
    assert result[1] == 2
    assert result[2] == 3


def test_pack_mixed_types():
    """Test packing mixed types."""
    code = """
import struct

data = struct.pack("<bhi", 1, 2, 3)
result = struct.unpack("<bhi", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 1
    assert result[1] == 2
    assert result[2] == 3


def test_pack_with_string_mixed():
    """Test packing mixed with string."""
    code = """
import struct

data = struct.pack("<i4s", 42, "test")
result = struct.unpack("<i4s", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 42
    assert result[1] == "test"


# ============================================================================
# CALCSIZE TESTS
# ============================================================================

def test_calcsize_byte():
    """Test calcsize for byte."""
    code = """
import struct

result = struct.calcsize("b")
"""
    env = run_code(code)
    assert env["result"] == 1


def test_calcsize_short():
    """Test calcsize for short."""
    code = """
import struct

result = struct.calcsize("h")
"""
    env = run_code(code)
    assert env["result"] == 2


def test_calcsize_int():
    """Test calcsize for int."""
    code = """
import struct

result = struct.calcsize("i")
"""
    env = run_code(code)
    assert env["result"] == 4


def test_calcsize_float():
    """Test calcsize for float."""
    code = """
import struct

result = struct.calcsize("f")
"""
    env = run_code(code)
    assert env["result"] == 4


def test_calcsize_string():
    """Test calcsize for string."""
    code = """
import struct

result = struct.calcsize("10s")
"""
    env = run_code(code)
    assert env["result"] == 10


def test_calcsize_padding():
    """Test calcsize with padding."""
    code = """
import struct

result = struct.calcsize("bxh")
"""
    env = run_code(code)
    assert env["result"] == 4  # 1 + 1 + 2


def test_calcsize_complex():
    """Test calcsize for complex format."""
    code = """
import struct

result = struct.calcsize("<i4sh")
"""
    env = run_code(code)
    assert env["result"] == 10  # 4 + 4 + 2


# ============================================================================
# BYTE ORDER TESTS
# ============================================================================

def test_network_byte_order():
    """Test network (big-endian) byte order."""
    code = """
import struct

data = struct.pack("!h", 258)
result = struct.unpack("!h", data)
"""
    env = run_code(code)
    assert env["result"][0] == 258


def test_native_byte_order():
    """Test native byte order."""
    code = """
import struct

data = struct.pack("@h", 258)
result = struct.unpack("@h", data)
"""
    env = run_code(code)
    assert env["result"][0] == 258


def test_standard_byte_order():
    """Test standard byte order."""
    code = """
import struct

data = struct.pack("=h", 258)
result = struct.unpack("=h", data)
"""
    env = run_code(code)
    assert env["result"][0] == 258


# ============================================================================
# EDGE CASES
# ============================================================================

def test_pack_zero():
    """Test packing zero."""
    code = """
import struct

data = struct.pack("<i", 0)
result = struct.unpack("<i", data)
"""
    env = run_code(code)
    assert env["result"][0] == 0


def test_pack_max_byte():
    """Test packing max unsigned byte."""
    code = """
import struct

data = struct.pack("B", 255)
result = struct.unpack("B", data)
"""
    env = run_code(code)
    assert env["result"][0] == 255


def test_pack_max_short():
    """Test packing max unsigned short."""
    code = """
import struct

data = struct.pack("<H", 65535)
result = struct.unpack("<H", data)
"""
    env = run_code(code)
    assert env["result"][0] == 65535


def test_pack_min_signed_byte():
    """Test packing min signed byte."""
    code = """
import struct

data = struct.pack("b", -128)
result = struct.unpack("b", data)
"""
    env = run_code(code)
    assert env["result"][0] == -128


def test_pack_max_signed_byte():
    """Test packing max signed byte."""
    code = """
import struct

data = struct.pack("b", 127)
result = struct.unpack("b", data)
"""
    env = run_code(code)
    assert env["result"][0] == 127


# ============================================================================
# REAL-WORLD USE CASES
# ============================================================================

def test_network_packet_header():
    """Test packing/unpacking a network packet header."""
    code = """
import struct

# Pack: version(1), type(1), length(2), id(4)
data = struct.pack("!BBHi", 1, 2, 1024, 12345)
result = struct.unpack("!BBHi", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 1
    assert result[1] == 2
    assert result[2] == 1024
    assert result[3] == 12345


def test_file_header():
    """Test packing/unpacking a file header."""
    code = """
import struct

# Pack: magic(4 chars), version(2), flags(2), size(4)
data = struct.pack("<4sHHi", "TEST", 1, 0, 1000)
result = struct.unpack("<4sHHi", data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == "TEST"
    assert result[1] == 1
    assert result[2] == 0
    assert result[3] == 1000


def test_coordinates():
    """Test packing/unpacking coordinate data."""
    code = """
import struct

# Pack: x(float), y(float), z(float)
data = struct.pack("<fff", 1.0, 2.0, 3.0)
result = struct.unpack("<fff", data)
"""
    env = run_code(code)
    result = env["result"]
    assert abs(result[0] - 1.0) < 0.01
    assert abs(result[1] - 2.0) < 0.01
    assert abs(result[2] - 3.0) < 0.01


def test_struct_class_and_iter_unpack_ffi(monkeypatch):
    """The FFI struct wrapper lacked Struct and iter_unpack
    ("Attribute 'Struct' not found")."""
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run_code("""
import struct
s = struct.Struct("!H")
s_size = s.size
packed = s.pack(1)
unpacked = s.unpack(b"\\x00\\x01")
vals = struct.iter_unpack("!H", b"\\x00\\x01\\x00\\x02")
""")
    assert env["s_size"] == 2
    assert env["packed"] == b"\x00\x01"
    assert list(env["unpacked"]) == [1]
    assert [list(v) for v in env["vals"]] == [[1], [2]]
