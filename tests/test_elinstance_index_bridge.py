"""Regression test: an EL class implementing __index__ got flattened
to its field dict by el_to_python before reaching a Python function
that uses the native PyNumber_Index protocol (e.g. struct.pack),
crashing with "required argument is not an integer" instead of using
the __index__ result, matching real Python's own struct.pack(fmt, obj)
behavior on an object defining __index__."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_index_used_by_struct_pack(monkeypatch):
    env = run("""
import struct

class Idx:
    def __index__():
        return 5

r = struct.pack("B", Idx())
""", monkeypatch)
    assert env["r"] == b"\x05"
