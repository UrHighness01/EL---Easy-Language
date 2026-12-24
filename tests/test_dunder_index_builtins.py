"""Regression test: several builtins that accept an int accepted only a
plain int, not a custom int-like ELInstance implementing __index__
(falling back to __int__) - unlike the real Python builtins they mirror,
which all go through the __index__ protocol.

- range(MyInt(3)) raised "int() argument must be a string, a bytes-like
  object or a real number, not 'ELInstance'" (range() used plain Python
  int() directly instead of EL's own __index__-aware int() builtin).
- bin()/hex()/oct() had the same bug.
- "x" * MyInt(3) (sequence repetition) raised "can't multiply sequence
  by non-int of type 'ELInstance'" - in real Python this goes through
  __index__, not __mul__/__rmul__, so a MyInt defining only __index__
  (no __mul__) hit no dunder dispatch at all.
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


MYINT_CLASS = """
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v
"""


def test_range_accepts_dunder_index():
    interp = run_code(MYINT_CLASS + """
result = list(range(MyInt(3)))
"""
    )
    assert interp.env.get("result") == [0, 1, 2]


def test_bin_hex_oct_accept_dunder_index():
    interp = run_code(MYINT_CLASS + """
r_bin = bin(MyInt(5))
r_hex = hex(MyInt(255))
r_oct = oct(MyInt(8))
"""
    )
    assert interp.env.get("r_bin") == "0b101"
    assert interp.env.get("r_hex") == "0xff"
    assert interp.env.get("r_oct") == "0o10"


def test_string_and_list_repetition_accept_dunder_index():
    interp = run_code(MYINT_CLASS + """
r_str = "ab" * MyInt(3)
r_list = [1, 2] * MyInt(2)
r_rmul_str = MyInt(3) * "ab"
"""
    )
    assert interp.env.get("r_str") == "ababab"
    assert interp.env.get("r_list") == [1, 2, 1, 2]
    assert interp.env.get("r_rmul_str") == "ababab"
