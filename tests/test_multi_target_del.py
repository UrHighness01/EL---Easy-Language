"""Regression test: `del a, b` (comma-separated multiple targets in one
del statement) raised "Unexpected token COMMA" - the parser only ever
parsed a single del target.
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


def test_del_two_variables():
    interp = run_code("""
a = 1
b = 2
del a, b
caught_a = false
caught_b = false
try:
    print(a)
except NameError:
    caught_a = true
try:
    print(b)
except NameError:
    caught_b = true
""")
    assert interp.env.get("caught_a") is True
    assert interp.env.get("caught_b") is True


def test_del_dict_keys():
    interp = run_code("""
d = {"a": 1, "b": 2, "c": 3}
del d["a"], d["b"]
""")
    assert interp.env.get("d") == {"c": 3}


def test_del_attributes():
    interp = run_code("""
class Foo:
    def __init__():
        self.x = 1
        self.y = 2
f = Foo()
del f.x, f.y
r_x = hasattr(f, "x")
r_y = hasattr(f, "y")
""")
    assert interp.env.get("r_x") is False
    assert interp.env.get("r_y") is False


def test_single_del_target_still_works():
    interp = run_code("""
a = 1
del a
caught = false
try:
    print(a)
except NameError:
    caught = true
""")
    assert interp.env.get("caught") is True
