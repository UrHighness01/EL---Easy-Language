r"""
Regression test: octal escape sequences in bytes literals (b"\ooo") must
wrap modulo 256, matching CPython's b"\400" == b"\x00", rather than
producing the full Unicode codepoint (which crashed when encoding the
literal to bytes for codepoints above 255).
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bytes_octal_escape_wraps_mod_256():
    interp = run('x = b"\\400"')
    assert interp.env.get("x") == b"\x00"


def test_bytes_octal_escape_511_wraps_to_0xff():
    interp = run('x = b"\\777"')
    assert interp.env.get("x") == b"\xff"


def test_bytes_octal_escape_within_range_unaffected():
    interp = run('x = b"\\101"')
    assert interp.env.get("x") == b"A"


def test_str_octal_escape_still_produces_full_codepoint():
    # Non-bytes str literals are unaffected by the bytes-only masking.
    interp = run('x = "\\777"')
    assert interp.env.get("x") == chr(0o777)
