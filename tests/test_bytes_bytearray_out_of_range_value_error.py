"""
Regression: bytes()/bytearray() from an iterable of out-of-range ints
(e.g. bytes([300]) or bytearray([-1])) must raise ValueError, matching
CPython, not a TypeError that the cannot-convert wrapper mistakenly
produced by catching and re-wrapping every exception from the underlying
conversion, including ValueError.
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


def test_bytes_from_list_value_too_large_raises_value_error():
    interp = run(textwrap.dedent("""
    result = null
    try:
        b = bytes([300])
        result = "no error"
    except ValueError as e:
        result = str(e)
    """))
    r = interp.env.get('result')
    assert "range" in r or "256" in r


def test_bytes_from_list_negative_value_raises_value_error():
    interp = run(textwrap.dedent("""
    result = null
    try:
        b = bytes([-1])
        result = "no error"
    except ValueError as e:
        result = str(e)
    """))
    r = interp.env.get('result')
    assert "range" in r or "256" in r


def test_bytearray_from_list_value_too_large_raises_value_error():
    interp = run(textwrap.dedent("""
    result = null
    try:
        b = bytearray([300])
        result = "no error"
    except ValueError as e:
        result = str(e)
    """))
    r = interp.env.get('result')
    assert "range" in r or "256" in r


def test_bytes_from_list_noninteger_still_raises_type_error():
    # Sanity check: a genuine type mismatch (not a range violation) must
    # still surface as TypeError, not be mistaken for a ValueError path.
    interp = run(textwrap.dedent("""
    result = null
    try:
        b = bytes(["x"])
        result = "no error"
    except TypeError as e:
        result = str(e)
    """))
    r = interp.env.get('result')
    assert r != "no error"
