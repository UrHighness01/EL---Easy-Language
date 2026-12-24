"""Regression test: divmod(x, obj) never dispatched __rdivmod__ when
obj (the right-hand operand) was an ELInstance with a custom __rdivmod__
but the left operand was a plain builtin (e.g. int) - only the
left-is-ELInstance / __divmod__ side was handled, so
`divmod(5, Box(17))` raised "unsupported operand type(s) for divmod():
'int' and 'ELInstance'" instead of dispatching the reflected dunder.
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


def test_divmod_dispatches_dunder_on_left():
    interp = run_code("""
class Box:
    def __init__(v):
        self.v = v
    def __divmod__(other):
        return (self.v // other, self.v % other)

r = divmod(Box(17), 5)
""")
    assert interp.env.get("r") == (3, 2)


def test_divmod_dispatches_rdunder_on_right():
    interp = run_code("""
class Box:
    def __init__(v):
        self.v = v
    def __rdivmod__(other):
        return (other // self.v, other % self.v)

r = divmod(5, Box(17))
""")
    assert interp.env.get("r") == (0, 5)
