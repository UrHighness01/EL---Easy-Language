"""Regression test: the int()/float() builtins must dispatch __int__/
__float__ (and __index__ as a fallback) on ELInstance, mirroring the
already-correct dunder dispatch for bool()/str()."""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_float_dispatches_dunder_float():
    interp = run_code("""
class Half:
    def __float__():
        return 0.5

result = float(Half())
""")
    assert interp.env.get("result") == 0.5


def test_int_dispatches_dunder_int():
    interp = run_code("""
class Answer:
    def __int__():
        return 42

result = int(Answer())
""")
    assert interp.env.get("result") == 42


def test_int_falls_back_to_dunder_index():
    interp = run_code("""
class Idx:
    def __index__():
        return 7

result = int(Idx())
""")
    assert interp.env.get("result") == 7


def test_int_float_still_work_for_plain_values():
    interp = run_code("""
a = int("5")
b = float("2.5")
c = int()
d = float()
""")
    assert interp.env.get("a") == 5
    assert interp.env.get("b") == 2.5
    assert interp.env.get("c") == 0
    assert interp.env.get("d") == 0.0
