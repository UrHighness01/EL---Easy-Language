"""Regression test: memoryview was missing entirely ("Undefined
variable 'memoryview'"). Exposed as the real Python builtin directly -
EL's bytes/bytearray are already native Python bytes/bytearray, so
indexing/slicing it works for free through the existing generic
subscript dispatch.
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


def test_memoryview_indexing_and_slicing():
    interp = run_code("""
m = memoryview(b"hello")
r_index = m[0]
r_slice = bytes(m[1:3])
""")
    assert interp.env.get("r_index") == 104
    assert interp.env.get("r_slice") == b"el"


def test_memoryview_over_bytearray_shares_buffer():
    interp = run_code("""
b = bytearray(b"hello")
m = memoryview(b)
m[0] = 72
r = bytes(b)
""")
    assert interp.env.get("r") == b"Hello"
