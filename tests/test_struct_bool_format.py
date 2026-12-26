"""Regression test: struct.pack()/unpack() silently dropped the '?'
(bool) format character entirely - pack() produced an empty result and
unpack() returned an empty tuple, instead of a 1-byte 0x00/0x01 value,
despite real Python's struct module supporting it.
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


def test_bool_format_pack_unpack_roundtrip(capsys):
    code = """
import struct
print(struct.pack(">?", true))
print(struct.pack(">?", false))
print(struct.unpack(">?", struct.pack(">?", true)))
print(struct.calcsize(">?"))
print(struct.unpack(">3?", struct.pack(">3?", true, false, true)))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "b'\\x01'",
        "b'\\x00'",
        "(True,)",
        "1",
        "(True, False, True)",
    ]
