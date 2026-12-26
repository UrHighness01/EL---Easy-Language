"""Regression test: base64.b64decode()/b32decode()/b16decode()/
urlsafe_b64decode() crashed with a KeyError when given bytes input
(e.g. b64decode(b"...")) rather than str, since their internal
char-to-value lookup tables are keyed by str characters but iterating
bytes yields ints - despite real Python's base64 module accepting
either str or bytes-like input to its decode functions.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_b64decode_accepts_bytes(capsys):
    code = """
import base64
print(base64.b64decode(b"aGVsbG8="))
print(base64.b64decode("aGVsbG8="))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out[0] == out[1]
