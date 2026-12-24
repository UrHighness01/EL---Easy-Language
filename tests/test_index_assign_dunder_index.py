"""Regression test: assigning through a subscript whose index is an
ELInstance implementing __index__ (`a[MyInt(1)] = 99`) crashed with
"bytearray indices must be integers or slices, not ELInstance" instead
of dispatching __index__ first, the way the read path (`a[MyInt(1)]`)
already did.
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


def test_index_assign_dispatches_dunder_index_on_bytearray():
    interp = run_code("""
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

a = bytearray(5)
a[MyInt(1)] = 99
""")
    assert interp.env.get("a") == bytearray([0, 99, 0, 0, 0])


def test_index_assign_dispatches_dunder_index_on_list():
    interp = run_code("""
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

l = [0, 0, 0]
l[MyInt(2)] = "x"
""")
    assert interp.env.get("l") == [0, 0, "x"]


def test_plain_int_index_assign_still_works():
    interp = run_code("""
l = [0, 0, 0]
l[1] = 5
""")
    assert interp.env.get("l") == [0, 5, 0]
