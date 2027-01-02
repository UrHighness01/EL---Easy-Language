"""
Regression test: bytes()/bytearray() from a str with no encoding argument
must raise TypeError("string argument without an encoding"), matching
CPython, instead of silently defaulting to utf-8.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str) -> Interpreter:
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bytes_from_str_without_encoding_raises_type_error():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        x = bytes("abc")
    except TypeError as e:
        caught = str(e)
    """))
    assert interp.env.get('caught') == "string argument without an encoding"


def test_bytearray_from_str_without_encoding_raises_type_error():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        x = bytearray("abc")
    except TypeError as e:
        caught = str(e)
    """))
    assert interp.env.get('caught') == "string argument without an encoding"


def test_bytes_from_str_with_encoding_still_works():
    interp = run(textwrap.dedent("""
    x = bytes("abc", "utf-8")
    """))
    assert interp.env.get('x') == b"abc"


def test_bytearray_from_str_with_encoding_still_works():
    interp = run(textwrap.dedent("""
    x = bytearray("abc", "utf-8")
    """))
    assert interp.env.get('x') == bytearray(b"abc")
