"""Regression test: struct.pack()/unpack() had no support at all for
'l'/'L' (long) or 'q'/'Q' (long long) format characters - pack()
silently produced nothing for them and unpack() returned nothing,
despite real Python's struct module supporting all four.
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


def test_longlong_and_long_pack_unpack_roundtrip(capsys):
    code = """
import struct
print(struct.pack(">q", 123456789012))
print(struct.unpack(">q", struct.pack(">q", -123456789012)))
print(struct.pack(">Q", 123456789012))
print(struct.pack(">l", 100000))
print(struct.unpack(">l", struct.pack(">l", -100000)))
print(struct.calcsize(">qQlL"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "b'\\x00\\x00\\x00\\x1c\\xbe\\x99\\x1a\\x14'",
        "(-123456789012,)",
        "b'\\x00\\x00\\x00\\x1c\\xbe\\x99\\x1a\\x14'",
        "b'\\x00\\x01\\x86\\xa0'",
        "(-100000,)",
        "24",
    ]
