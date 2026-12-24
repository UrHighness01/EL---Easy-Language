"""Regression tests: ELInstance numeric protocol bridges (__int__/__float__/__index__).

Python-level conversions like "%d" % obj or "%x" % obj go through
Python's PyNumber_Long / __index__, which previously didn't see an EL
class's __int__/__index__ dunders (failing with "a real number is
required, not ELInstance").
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_percent_format_int_and_float_dunders():
    interp = run("""
class V:
    def __int__():
        return 7
    def __index__():
        return 8
class F:
    def __float__():
        return 2.5
v = V()
f = F()
r1 = "%d" % v
r2 = "%x" % v
r3 = "%.1f" % f
r4 = int(v)
r5 = hex(v)
""")
    assert interp.env.get("r1") == "7"
    assert interp.env.get("r2") == "8"
    assert interp.env.get("r3") == "2.5"
    assert interp.env.get("r4") == 7
    assert interp.env.get("r5") == "0x8"


def test_float_bridge_used_by_python_conversion():
    interp = run("""
class F:
    def __float__():
        return 2.5
r = float(F())
""")
    assert interp.env.get("r") == 2.5
