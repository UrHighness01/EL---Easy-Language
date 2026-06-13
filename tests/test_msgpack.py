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
# BASIC TYPES TESTS
# ============================================================================

def test_encode_none():
    """Test encoding None/null."""
    code = """
import msgpack

result = msgpack.msgpack_encode(null)
"""
    env = run_code(code)
    assert ord(env["result"][0]) == 0xc0


def test_encode_true():
    """Test encoding true."""
    code = """
import msgpack

result = msgpack.msgpack_encode(true)
"""
    env = run_code(code)
    assert ord(env["result"][0]) == 0xc3


def test_encode_false():
    """Test encoding false."""
    code = """
import msgpack

result = msgpack.msgpack_encode(false)
"""
    env = run_code(code)
    assert ord(env["result"][0]) == 0xc2


def test_roundtrip_none():
    """Test roundtrip for None."""
    code = """
import msgpack

data = msgpack.msgpack_packb(null)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] is None


def test_roundtrip_true():
    """Test roundtrip for true."""
    code = """
import msgpack

data = msgpack.msgpack_packb(true)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] is True


def test_roundtrip_false():
    """Test roundtrip for false."""
    code = """
import msgpack

data = msgpack.msgpack_packb(false)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] is False


# ============================================================================
# INTEGER TESTS
# ============================================================================

def test_positive_fixint():
    """Test positive fixint (0-127)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(42)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 42


def test_negative_fixint():
    """Test negative fixint (-32 to -1)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-1)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -1


def test_uint8():
    """Test uint8 (128-255)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(200)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 200


def test_int8():
    """Test int8 (-128 to -33)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-100)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -100


def test_uint16():
    """Test uint16."""
    code = """
import msgpack

data = msgpack.msgpack_packb(1000)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 1000


def test_int16():
    """Test int16."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-1000)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -1000


def test_uint32():
    """Test uint32."""
    code = """
import msgpack

data = msgpack.msgpack_packb(100000)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 100000


def test_int32():
    """Test int32."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-100000)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -100000


# ============================================================================
# STRING TESTS
# ============================================================================

def test_empty_string():
    """Test empty string."""
    code = """
import msgpack

data = msgpack.msgpack_packb("")
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == ""


def test_fixstr():
    """Test fixstr (0-31 chars)."""
    code = """
import msgpack

data = msgpack.msgpack_packb("hello")
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == "hello"


def test_str8():
    """Test str8 (32-255 chars)."""
    code = """
import msgpack

text = "a" * 50
data = msgpack.msgpack_packb(text)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == "a" * 50


def test_str16():
    """Test str16 (256+ chars)."""
    code = """
import msgpack

text = "b" * 300
data = msgpack.msgpack_packb(text)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == "b" * 300


# ============================================================================
# ARRAY TESTS
# ============================================================================

def test_empty_array():
    """Test empty array."""
    code = """
import msgpack

data = msgpack.msgpack_packb([])
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == []


def test_fixarray():
    """Test fixarray (0-15 elements)."""
    code = """
import msgpack

data = msgpack.msgpack_packb([1, 2, 3])
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == [1, 2, 3]


def test_array16():
    """Test array16 (16+ elements)."""
    code = """
import msgpack

arr = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17]
data = msgpack.msgpack_packb(arr)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    expected = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17]
    assert env["result"] == expected


@pytest.mark.xfail(reason="EL variable scoping issue with nested recursive calls in while loops")
def test_nested_array():
    """Test nested arrays."""
    code = """
import msgpack

data = msgpack.msgpack_packb([1, [2, 3], 4])
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == [1, [2, 3], 4]


def test_mixed_array():
    """Test array with mixed types."""
    code = """
import msgpack

data = msgpack.msgpack_packb([1, "test", true, null])
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0] == 1
    assert result[1] == "test"
    assert result[2] is True
    assert result[3] is None


# ============================================================================
# MAP TESTS
# ============================================================================

def test_empty_map():
    """Test empty map."""
    code = """
import msgpack

data = msgpack.msgpack_packb({})
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == {}


def test_fixmap():
    """Test fixmap (0-15 keys)."""
    code = """
import msgpack

data = msgpack.msgpack_packb({"a": 1, "b": 2})
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result["a"] == 1
    assert result["b"] == 2


def test_map16():
    """Test map16 (16+ keys)."""
    code = """
import msgpack

obj = {"a": 1, "b": 2, "c": 3, "d": 4, "e": 5, "f": 6, "g": 7, "h": 8, "i": 9, "j": 10, "k": 11, "l": 12, "m": 13, "n": 14, "o": 15, "p": 16, "q": 17}
data = msgpack.msgpack_packb(obj)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result["a"] == 1
    assert result["q"] == 17


def test_nested_map():
    """Test nested maps."""
    code = """
import msgpack

data = msgpack.msgpack_packb({"outer": {"inner": 42}})
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"]["outer"]["inner"] == 42


def test_mixed_map():
    """Test map with mixed value types."""
    code = """
import msgpack

data = msgpack.msgpack_packb({"num": 42, "str": "test", "bool": true, "none": null})
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result["num"] == 42
    assert result["str"] == "test"
    assert result["bool"] is True
    assert result["none"] is None


# ============================================================================
# COMPLEX STRUCTURES
# ============================================================================

@pytest.mark.xfail(reason="EL variable scoping issue with nested recursive calls in while loops")
def test_array_of_maps():
    """Test array containing maps."""
    code = """
import msgpack

data = msgpack.msgpack_packb([{"a": 1}, {"b": 2}])
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result[0]["a"] == 1
    assert result[1]["b"] == 2


def test_map_of_arrays():
    """Test map containing arrays."""
    code = """
import msgpack

data = msgpack.msgpack_packb({"nums": [1, 2, 3], "strs": ["a", "b"]})
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result["nums"] == [1, 2, 3]
    assert result["strs"] == ["a", "b"]


def test_deeply_nested():
    """Test deeply nested structure."""
    code = """
import msgpack

obj = {"level1": {"level2": {"level3": [1, 2, {"level4": "deep"}]}}}
data = msgpack.msgpack_packb(obj)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"]["level1"]["level2"]["level3"][2]["level4"] == "deep"


@pytest.mark.xfail(reason="EL variable scoping issue with nested recursive calls in while loops")
def test_user_data():
    """Test realistic user data structure."""
    code = """
import msgpack

user = {"id": 12345, "name": "Alice", "email": "alice@example.com", "active": true, "roles": ["admin", "user"], "metadata": {"created": "2024-01-01", "updated": "2024-01-15"}}
data = msgpack.msgpack_packb(user)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    result = env["result"]
    assert result["id"] == 12345
    assert result["name"] == "Alice"
    assert result["roles"][0] == "admin"
    assert result["metadata"]["created"] == "2024-01-01"


# ============================================================================
# EDGE CASES
# ============================================================================

def test_zero():
    """Test zero value."""
    code = """
import msgpack

data = msgpack.msgpack_packb(0)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 0


def test_boundary_127():
    """Test boundary at 127 (max positive fixint)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(127)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 127


def test_boundary_128():
    """Test boundary at 128 (min uint8)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(128)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == 128


def test_boundary_negative_32():
    """Test boundary at -32 (min negative fixint)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-32)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -32


def test_boundary_negative_33():
    """Test boundary at -33 (max int8)."""
    code = """
import msgpack

data = msgpack.msgpack_packb(-33)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == -33


def test_string_31_chars():
    """Test string with exactly 31 chars (max fixstr)."""
    code = """
import msgpack

text = "a" * 31
data = msgpack.msgpack_packb(text)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == "a" * 31


def test_string_32_chars():
    """Test string with exactly 32 chars (min str8)."""
    code = """
import msgpack

text = "b" * 32
data = msgpack.msgpack_packb(text)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert env["result"] == "b" * 32


def test_array_15_elements():
    """Test array with exactly 15 elements (max fixarray)."""
    code = """
import msgpack

arr = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
data = msgpack.msgpack_packb(arr)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert len(env["result"]) == 15


def test_array_16_elements():
    """Test array with exactly 16 elements (min array16)."""
    code = """
import msgpack

arr = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]
data = msgpack.msgpack_packb(arr)
result = msgpack.msgpack_unpackb(data)
"""
    env = run_code(code)
    assert len(env["result"]) == 16
