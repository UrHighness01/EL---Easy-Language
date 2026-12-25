"""Tests for bytes and bytearray types in EL."""
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def run_expr(expr: str):
    env = run(f"__result__ = {expr}")
    return env["__result__"]


# ── Construction ─────────────────────────────────────────────────────────────

def test_bytes_empty():
    v = run_expr("bytes()")
    assert v == b""
    assert isinstance(v, bytes)


def test_bytes_from_int():
    v = run_expr("bytes(4)")
    assert v == b"\x00\x00\x00\x00"


def test_bytes_from_list():
    v = run_expr("bytes([65, 66, 67])")
    assert v == b"ABC"


def test_bytes_from_string():
    v = run_expr('bytes("hello", "utf-8")')
    assert v == b"hello"


def test_bytes_from_bytes():
    v = run_expr('bytes(bytes([1, 2, 3]))')
    assert v == bytes([1, 2, 3])


def test_bytearray_empty():
    v = run_expr("bytearray()")
    assert v == bytearray()
    assert isinstance(v, bytearray)


def test_bytearray_from_int():
    v = run_expr("bytearray(3)")
    assert v == bytearray(3)


def test_bytearray_from_list():
    v = run_expr("bytearray([10, 20, 30])")
    assert v == bytearray([10, 20, 30])


def test_bytearray_from_string():
    v = run_expr('bytearray("hi", "utf-8")')
    assert v == bytearray(b"hi")


def test_bytearray_from_bytes():
    v = run_expr("bytearray(bytes([7, 8, 9]))")
    assert v == bytearray([7, 8, 9])


# ── Indexing & slicing ────────────────────────────────────────────────────────

def test_bytes_index():
    v = run_expr("bytes([65, 66, 67])[0]")
    assert v == 65


def test_bytes_negative_index():
    v = run_expr("bytes([65, 66, 67])[-1]")
    assert v == 67


def test_bytes_slice():
    v = run_expr("bytes([1, 2, 3, 4])[1:3]")
    assert v == bytes([2, 3])


def test_bytearray_index():
    v = run_expr("bytearray([10, 20, 30])[1]")
    assert v == 20


# ── Length ────────────────────────────────────────────────────────────────────

def test_bytes_len():
    v = run_expr("len(bytes([1, 2, 3]))")
    assert v == 3


def test_bytearray_len():
    v = run_expr("len(bytearray(5))")
    assert v == 5


# ── Concatenation ─────────────────────────────────────────────────────────────

def test_bytes_concat():
    v = run_expr("bytes([1, 2]) + bytes([3, 4])")
    assert v == bytes([1, 2, 3, 4])


def test_bytes_repeat():
    v = run_expr("bytes([0]) * 3")
    assert v == bytes([0, 0, 0])


# ── Membership ────────────────────────────────────────────────────────────────

def test_bytes_in():
    v = run_expr("65 in bytes([65, 66, 67])")
    assert v is True


def test_bytes_not_in():
    v = run_expr("99 in bytes([65, 66, 67])")
    assert v is False


# ── Iteration ─────────────────────────────────────────────────────────────────

def test_bytes_iteration():
    env = run("""
result = []
for b in bytes([10, 20, 30]):
    append(result, b)
""")
    assert env["result"] == [10, 20, 30]


# ── Methods ───────────────────────────────────────────────────────────────────

def test_bytes_hex():
    v = run_expr("bytes([255, 0, 16]).hex()")
    assert v == "ff0010"


def test_bytes_decode():
    v = run_expr('bytes([72, 101, 108, 108, 111]).decode("utf-8")')
    assert v == "Hello"


def test_bytes_decode_default():
    v = run_expr('bytes([65, 66]).decode()')
    assert v == "AB"


def test_bytearray_hex():
    v = run_expr("bytearray([255, 16]).hex()")
    assert v == "ff10"


def test_bytearray_decode():
    v = run_expr('bytearray([87, 111]).decode("utf-8")')
    assert v == "Wo"


def test_bytearray_append():
    env = run("""
ba = bytearray([1, 2])
ba.append(3)
""")
    assert env["ba"] == bytearray([1, 2, 3])


def test_bytearray_mutate_index():
    env = run("""
ba = bytearray([1, 2, 3])
ba[0] = 99
""")
    assert env["ba"] == bytearray([99, 2, 3])


# ── bytes_fromhex ─────────────────────────────────────────────────────────────

def test_bytes_fromhex():
    v = run_expr('bytes_fromhex("ff0010")')
    assert v == bytes([255, 0, 16])


# ── type() name ───────────────────────────────────────────────────────────────

def test_bytes_type_name():
    v = run_expr("type(bytes([1]))")
    assert v == "bytes"


def test_bytearray_type_name():
    v = run_expr("type(bytearray([1]))")
    assert v == "bytearray"


# ── Comparison ────────────────────────────────────────────────────────────────

def test_bytes_equality():
    v = run_expr("bytes([1, 2, 3]) == bytes([1, 2, 3])")
    assert v is True


def test_bytes_inequality():
    v = run_expr("bytes([1, 2]) == bytes([1, 3])")
    assert v is False


# ── str_encode / decode round-trip ───────────────────────────────────────────

def test_str_encode_decode_roundtrip():
    env = run("""
original = "Hello, EL!"
encoded = str_encode(original, "utf-8")
decoded = encoded.decode("utf-8")
""")
    assert env["decoded"] == "Hello, EL!"


def test_byte_string_literal_basic():
    r = run_expr('b"hello"')
    assert r == b"hello"


def test_byte_string_literal_single_quote():
    r = run_expr("b'hi'")
    assert r == b"hi"


def test_byte_string_literal_with_escape():
    r = run_expr('b"a\\nb"')
    assert r == b"a\nb"


def test_byte_string_literal_is_bytes_type():
    env = run("""
b = b"x"
r = type(b)
r_isinstance = isinstance(b, bytes)
""")
    assert env["r"] == "bytes"
    assert env["r_isinstance"] is True


def test_byte_string_literal_len():
    r = run_expr('len(b"hello")')
    assert r == 5


def test_bytes_dispatches_dunder_bytes():
    # Regression test: bytes(x) never dispatched __bytes__ at all -
    # builtin_bytes was registered as a plain Python function with no
    # interpreter reference, so it could never dispatch any EL dunder
    # and always fell straight to trying to iterate x as a sequence of
    # ints, raising "cannot convert ELInstance to bytes: ... not
    # iterable" on any ELInstance regardless of whether it defined
    # __bytes__.
    env = run("""
class B:
    def __bytes__():
        return b"hello"

r = bytes(B())
""")
    assert env["r"] == b"hello"
