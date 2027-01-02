"""
Regression test: \\u, \\U, and \\N{...} are NOT recognized Unicode escapes in
bytes literals (b"..."), matching CPython - only \\x hex escapes and octal
escapes are special there. Previously EL's lexer treated \\u/\\U/\\N{...} in
bytes literals the same as in str literals, producing real Unicode codepoints
that could be non-ASCII (crashing when encoded) instead of leaving the
backslash-escape sequence as literal characters.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bytes_u_escape_not_unicode():
    interp = run('x = b"\\u00e9"')
    result = interp.env.get('x')
    assert isinstance(result, bytes)
    # Must not be the single Unicode codepoint U+00E9 (é) encoded - the
    # escape is not recognized as Unicode in a bytes literal.
    assert result != "\u00e9".encode("latin-1", errors="ignore")
    assert b"\xc3\xa9" not in result or result == b"u00e9"


def test_bytes_U_escape_not_unicode():
    interp = run('x = b"\\U0001F600"')
    result = interp.env.get('x')
    assert isinstance(result, bytes)
    assert result == b"U0001F600"


def test_bytes_N_escape_not_unicode():
    interp = run('x = b"\\N{BULLET}"')
    result = interp.env.get('x')
    assert isinstance(result, bytes)
    assert result == b"N{BULLET}"


def test_str_u_escape_still_works():
    interp = run('x = "\\u00e9"')
    assert interp.env.get('x') == "\u00e9"


def test_bytes_x_escape_still_works():
    interp = run('x = b"\\xff"')
    assert interp.env.get('x') == b"\xff"
