"""Regression test: pow(base, exp) builtin dispatched __pow__ only for the
3-arg modular form, not the common 2-arg form, and never __rpow__.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_pow_builtin_dispatches_pow_and_rpow():
    interp = run("""
class N:
    def __init__(v):
        self.v = v
    def __pow__(other):
        return "pow:" + str(self.v) + "," + str(other)
    def __rpow__(other):
        return "rpow:" + str(other)

n = N(2)
r1 = pow(n, 3)
r2 = pow(3, n)
r3 = pow(2, 10, 1000)
r4 = pow(2, 10)
""")
    assert interp.env.get("r1") == "pow:2,3"
    assert interp.env.get("r2") == "rpow:3"
    assert interp.env.get("r3") == 24
    assert interp.env.get("r4") == 1024
