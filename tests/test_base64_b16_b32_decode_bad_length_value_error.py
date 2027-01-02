"""
Regression: base64.b16decode()/b32decode() previously silently accepted
malformed-length input instead of raising ValueError, matching CPython's
binascii.Error("Odd-length string") / Error("Incorrect padding").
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


def test_b16decode_odd_length_raises_value_error():
    interp = run(textwrap.dedent("""
    import base64
    result = null
    try:
        base64.b16decode("A")
    except ValueError as e:
        result = str(e)
    """))
    result = interp.env.get('result')
    assert result is not None
    assert "odd" in result.lower()


def test_b32decode_bad_length_raises_value_error():
    interp = run(textwrap.dedent("""
    import base64
    result = null
    try:
        base64.b32decode("AAAAA")
    except ValueError as e:
        result = str(e)
    """))
    result = interp.env.get('result')
    assert result is not None
    assert "padding" in result.lower()


def test_b16decode_valid_length_still_works():
    interp = run(textwrap.dedent("""
    import base64
    result = base64.b16decode("4142")
    """))
    assert interp.env.get('result') == [65, 66]
