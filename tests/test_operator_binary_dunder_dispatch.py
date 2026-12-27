"""Regression test: operator.add/sub/mul/... and their in-place/reversed
counterparts, plus eq/ne/lt/le/gt/ge, didn't dispatch to an EL class
instance's __add__/__radd__/__iadd__/__eq__/etc - they either
flattened the instance to a plain dict or passed it straight to
Python's real operator module, which has no way to call an EL method.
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


def test_add_dispatches_to_dunder_and_rdunder():
    interp = run_code("""
class Num:
    def __init__(v):
        self.v = v
    def __add__(other):
        return Num(self.v + other)
    def __radd__(other):
        return Num(other + self.v)

import operator
r1 = operator.add(Num(5), 3).v
r2 = operator.add(3, Num(5)).v
""")
    assert interp.env.get("r1") == 8
    assert interp.env.get("r2") == 8


def test_iadd_dispatches_to_iadd_dunder():
    interp = run_code("""
class Num:
    def __init__(v):
        self.v = v
    def __iadd__(other):
        self.v = self.v + other
        return self

import operator
n = Num(5)
r = operator.iadd(n, 10)
""")
    assert interp.env.get("r").get_attr("v") == 15


def test_comparisons_dispatch_to_dunders():
    interp = run_code("""
class Num:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other
    def __lt__(other):
        return self.v < other

import operator
n = Num(5)
r_eq = operator.eq(n, 5)
r_lt = operator.lt(n, 10)
""")
    assert interp.env.get("r_eq") is True
    assert interp.env.get("r_lt") is True


def test_mul_sub_truediv_still_work_for_plain_values():
    interp = run_code("""
import operator
r1 = operator.mul(3, 4)
r2 = operator.sub(10, 3)
r3 = operator.truediv(10, 4)
""")
    assert interp.env.get("r1") == 12
    assert interp.env.get("r2") == 7
    assert interp.env.get("r3") == 2.5
