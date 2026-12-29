"""float(C()) requires __float__ to return an actual float.

CPython rejects int/bool/str returns from __float__ with
TypeError("C.__float__ returned non-float (type int)"). EL previously
coerced an int return (float(1) -> 1.0) instead of raising.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_float_dunder_returning_int_raises_type_error():
    env = run("""
class C:
    def __float__(): return 1
try:
    float(C())
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "C.__float__ returned non-float (type int)"


def test_float_dunder_returning_bool_raises_type_error():
    env = run("""
class C:
    def __float__(): return true
try:
    float(C())
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == "C.__float__ returned non-float (type bool)"


def test_float_dunder_returning_float_works():
    env = run("""
class C:
    def __float__(): return 0.5
r = float(C())
""")
    assert env["r"] == 0.5


def test_float_index_fallback_still_works():
    env = run("""
class C:
    def __index__(): return 3
r = float(C())
""")
    assert env["r"] == 3.0
