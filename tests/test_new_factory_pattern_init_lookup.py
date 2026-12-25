"""Regression test: the factory pattern (a __new__ that returns an
instance of a *different*, more specific class than the one actually
invoked, e.g. `Factory("a")` returning a SubA instance) never ran the
returned instance's own __init__ - __init__ was looked up on the
originally-invoked class (Factory) instead of the actual returned
instance's class (SubA), matching real Python's
`type(obj).__init__(obj, ...)` rule rather than `cls.__init__`.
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


def test_factory_new_runs_returned_instance_own_init():
    interp = run_code("""
class Factory:
    def __new__(kind, *args):
        if kind == "a":
            return super().__new__(SubA)
        return super().__new__(SubB)

class SubA(Factory):
    def __init__(kind, val):
        self.val = val

class SubB(Factory):
    def __init__(kind, val):
        self.val = val * 2

fa = Factory("a", 10)
fb = Factory("b", 10)
result = (type(fa).__name__, fa.val, type(fb).__name__, fb.val)
""")
    assert interp.env.values["result"] == ("SubA", 10, "SubB", 20)
