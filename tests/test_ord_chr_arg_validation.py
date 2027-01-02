"""Regression tests: ord()/chr()/bin()/hex()/oct() argument validation.

- ord(9) used to stringify its argument and return ord('9') == 57 instead
  of raising TypeError, ord(b'a') rejected a valid length-1 byte string,
  and ord('ab') raised ValueError instead of TypeError.
- chr(3.0) returned '\\x03' and chr('65') returned 'A' because both went
  through int() rather than the __index__ protocol.
- bin()/hex()/oct() likewise truncated/parsed floats and strings through
  int() instead of going through __index__ (bin(3.5) == '0b11').
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_ord_rejects_non_char_types_with_type_error():
    interp = run("""
t_int = ""
try:
    x = ord(9)
except TypeError as e:
    t_int = "TypeError"
t_bool = ""
try:
    x = ord(true)
except TypeError as e:
    t_bool = "TypeError"
t_float = ""
try:
    x = ord(1.5)
except TypeError as e:
    t_float = "TypeError"
t_long_str = ""
try:
    x = ord("ab")
except TypeError as e:
    t_long_str = "TypeError"
t_empty = ""
try:
    x = ord("")
except TypeError as e:
    t_empty = "TypeError"
t_long_bytes = ""
try:
    x = ord(b"ab")
except TypeError as e:
    t_long_bytes = "TypeError"
""")
    for name in ("t_int", "t_bool", "t_float", "t_long_str", "t_empty", "t_long_bytes"):
        assert interp.env.get(name) == "TypeError", name


def test_ord_accepts_single_char_str_and_single_byte_bytes():
    interp = run("""
a = ord("A")
b = ord("€")
c = ord(b"a")
d = ord(b"\\xff")
e = ord(bytearray(b"B"))
""")
    assert interp.env.get("a") == 65
    assert interp.env.get("b") == ord("€")
    assert interp.env.get("c") == 97
    assert interp.env.get("d") == 255
    assert interp.env.get("e") == 66


def test_ord_wrong_length_bytes_uses_string_wording_not_bytes():
    # Real CPython's message for a wrong-length bytes/bytearray argument
    # uses the same "character"/"string" wording as for str - it never
    # says "bytes"/"bytearray" here (verified identical on CPython 3.13
    # and 3.14), even though the rejected argument was bytes-like.
    interp = run("""
caught_bytes = ""
try:
    x = ord(b"ab")
except TypeError as e:
    caught_bytes = str(e)
caught_bytearray = ""
try:
    x = ord(bytearray(b"ab"))
except TypeError as e:
    caught_bytearray = str(e)
""")
    assert interp.env.get("caught_bytes") == "ord() expected a character, but string of length 2 found"
    assert interp.env.get("caught_bytearray") == "ord() expected a character, but string of length 2 found"


def test_chr_rejects_non_index_types_with_type_error():
    interp = run("""
t_float = ""
try:
    x = chr(3.0)
except TypeError as e:
    t_float = "TypeError"
t_str = ""
try:
    x = chr("65")
except TypeError as e:
    t_str = "TypeError"
t_bytes = ""
try:
    x = chr(b"A")
except TypeError as e:
    t_bytes = "TypeError"
t_neg = ""
try:
    x = chr(-1)
except ValueError as e:
    t_neg = "ValueError"
t_big = ""
try:
    x = chr(1114112)
except ValueError as e:
    t_big = "ValueError"
""")
    assert interp.env.get("t_float") == "TypeError"
    assert interp.env.get("t_str") == "TypeError"
    assert interp.env.get("t_bytes") == "TypeError"
    assert interp.env.get("t_neg") == "ValueError"
    assert interp.env.get("t_big") == "ValueError"


def test_chr_accepts_bool_and_dunder_index():
    interp = run("""
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

b = chr(true)
a = chr(MyInt(65))
""")
    assert interp.env.get("b") == "\x01"
    assert interp.env.get("a") == "A"


def test_bin_hex_oct_reject_non_index_types_with_type_error():
    interp = run("""
t_bin_float = ""
try:
    x = bin(3.5)
except TypeError as e:
    t_bin_float = "TypeError"
t_bin_str = ""
try:
    x = bin("3")
except TypeError as e:
    t_bin_str = "TypeError"
t_hex_float = ""
try:
    x = hex(3.9)
except TypeError as e:
    t_hex_float = "TypeError"
t_oct_str = ""
try:
    x = oct("8")
except TypeError as e:
    t_oct_str = "TypeError"
b = bin(5)
h = hex(255)
o = oct(8)
bb = bin(true)
""")
    assert interp.env.get("t_bin_float") == "TypeError"
    assert interp.env.get("t_bin_str") == "TypeError"
    assert interp.env.get("t_hex_float") == "TypeError"
    assert interp.env.get("t_oct_str") == "TypeError"
    assert interp.env.get("b") == "0b101"
    assert interp.env.get("h") == "0xff"
    assert interp.env.get("o") == "0o10"
    assert interp.env.get("bb") == "0b1"


def test_chr_out_of_range_uses_cpython_wording_not_handwritten_range():
    # Real CPython's message is "chr() arg not in range(0x110000)" -
    # not a hand-written "valid Unicode range (0x0 to 0x10FFFF)" phrasing.
    interp = run("""
caught_negative = ""
try:
    x = chr(-1)
except ValueError as e:
    caught_negative = str(e)
caught_too_big = ""
try:
    x = chr(1114112)
except ValueError as e:
    caught_too_big = str(e)
""")
    assert interp.env.get("caught_negative") == "chr() arg not in range(0x110000)"
    assert interp.env.get("caught_too_big") == "chr() arg not in range(0x110000)"
