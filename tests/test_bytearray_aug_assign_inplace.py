"""In-place bytearray *= must preserve object identity (like CPython's
bytearray.__imul__), mirroring the list *= path in _try_builtin_aug_assign.

Before the fix, `ba *= n` fell through to the binary `bytearray * int` which
builds a new bytearray, so `id(ba) == id(ba_before)` was False.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_bytearray_imul_preserves_identity():
    env = run("""
ba = bytearray(b'ab')
i0 = id(ba)
ba *= 2
r = [id(ba) == i0, list(ba)]
""")
    assert env["r"] == [True, [97, 98, 97, 98]]


def test_bytearray_imul_zero_clears_in_place():
    env = run("""
ba = bytearray(b'ab')
i0 = id(ba)
ba *= 0
r = [id(ba) == i0, len(ba)]
""")
    assert env["r"] == [True, 0]


def test_bytearray_imul_negative_clears_in_place():
    env = run("""
ba = bytearray(b'ab')
i0 = id(ba)
ba *= -3
r = [id(ba) == i0, len(ba)]
""")
    assert env["r"] == [True, 0]


def test_bytearray_imul_uses_index_dunder():
    env = run("""
class Idx:
    def __init__(n):
        self.n = n
    def __index__():
        return self.n

ba = bytearray(b'ab')
i0 = id(ba)
ba *= Idx(3)
r = [id(ba) == i0, list(ba)]
""")
    assert env["r"] == [True, [97, 98, 97, 98, 97, 98]]
