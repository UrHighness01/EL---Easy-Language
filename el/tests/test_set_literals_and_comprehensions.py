import pytest

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(src: str):
    interp = Interpreter()
    interp.current_file_name = "<test>"
    toks = Lexer(src).lex()
    prog = Parser(toks).parse()
    interp.exec(prog)
    return interp


def test_set_literal_basic():
    src = """
xs = {1, 2, 3}
ys = {1, 2, 2, 3}
zs = {}
"""
    interp = run(src)
    assert interp.env.get("xs") == {1, 2, 3}
    # duplicates collapse
    assert interp.env.get("ys") == {1, 2, 3}
    # {} is dict like Python
    assert interp.env.get("zs") == {}


def test_set_comprehension_basic():
    src = """
xs = {x * x for x in [1,2,3,3]}
ys = {x for x in [1,2,3] if x % 2 == 1}
zs = { (a+b) for a in [1,2] for b in [10,20] }
"""
    interp = run(src)
    assert interp.env.get("xs") == {1,4,9}
    assert interp.env.get("ys") == {1,3}
    assert interp.env.get("zs") == {11,21,12,22}


def test_set_builtin_constructor():
    src = """
xs = set([1,2,2,3])
empty = set()
"""
    interp = run(src)
    assert interp.env.get("xs") == {1,2,3}
    assert interp.env.get("empty") == set()
