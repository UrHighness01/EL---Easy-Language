"""Regression tests for \\x escape handling in b"..." literals.

Bytes-literal escapes like \\xff were encoded with UTF-8, re-encoding
the raw byte value as a Unicode codepoint's multi-byte UTF-8 sequence
(e.g. b"\\xff" became b'\\xc3\\xbf', 2 bytes instead of 1) instead of
producing the literal byte 0xFF directly.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_hex_escape_byte_literal_matches_python():
    interp = run("""
b = b"\\xff\\xfe"
r_len = len(b)
r_bytes = b
""")
    assert interp.env.get('r_len') == 2
    assert interp.env.get('r_bytes') == b"\xff\xfe"


def test_bytes_decode_round_trips_correctly():
    interp = run("""
b = b"\\x00\\x01\\xff"
r = b.decode("latin-1")
r_utf8_valid = b"hello".decode("utf-8")
""")
    assert interp.env.get('r') == "\x00\x01\xff"
    assert interp.env.get('r_utf8_valid') == "hello"


def test_ascii_bytes_literal_unaffected():
    interp = run("""
r = b"hello world"
r_len = len(r)
""")
    assert interp.env.get('r') == b"hello world"
    assert interp.env.get('r_len') == 11
